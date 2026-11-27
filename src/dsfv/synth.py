"""Synthetic DSFinV-K export generator with a software TSE (for tests and benchmarks).

The export is valid: sums agree, every receipt is signed. processData is formatted here independently
of dsfv.processdata so that the checker is tested against a second implementation of DSFinV-K Anhang I.
The log-message encoding follows the same reading of TR-03151 as the checker (see tsesig.py, ⚠ M0).
"""
from __future__ import annotations

import base64
import csv
import hashlib
import os
import random
from datetime import date, datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.x509.oid import NameOID

from . import der
from .schema import load_schema

CURVES = {"brainpoolP256r1": ec.BrainpoolP256R1, "brainpoolP384r1": ec.BrainpoolP384R1,
          "brainpoolP512r1": ec.BrainpoolP512R1, "P-256": ec.SECP256R1, "P-384": ec.SECP384R1}
ALGO_OID = {"ecdsa-plain-SHA256": ("0.4.0.127.0.7.1.1.4.1.3", hashes.SHA256),
            "ecdsa-plain-SHA384": ("0.4.0.127.0.7.1.1.4.1.4", hashes.SHA384),
            "ecdsa-plain-SHA512": ("0.4.0.127.0.7.1.1.4.1.5", hashes.SHA512)}
BERLIN = timezone(timedelta(hours=1))   # January (no DST) — times are written with explicit offsets
MENU = [("Phở bò", 1290, 2), ("Bún chả", 1350, 2), ("Gỏi cuốn (2 Stk.)", 590, 2), ("Cola 0,33l", 350, 1),
        ('Bier "Saigon"', 450, 1), ("Trà đá", 250, 1), ("Cơm rang", 1190, 2), ("Wasser", 280, 1)]
RATES = {1: 19, 2: 7}


def money(cents: int) -> str:
    s = "-" if cents < 0 else ""
    c = abs(cents)
    return f"{s}{c // 100}.{c % 100:02d}"


def net_of(brutto_cents: int, rate: int) -> int:
    # netto = brutto / (1 + rate) rounded half up (positive amounts in the generator)
    num = brutto_cents * 100
    den = 100 + rate
    q, r = divmod(num, den)
    return q + (1 if 2 * r >= den else 0)


class SoftTSE:
    def __init__(self, curve="brainpoolP384r1", algo="ecdsa-plain-SHA384", time_format="unixTime",
                 log_version=2, key_format="point", seed=None):
        self.key = ec.generate_private_key(CURVES[curve]())
        self.algo = algo
        self.oid, self.hash = ALGO_OID[algo]
        self.time_format = time_format
        self.log_version = log_version
        self.point = self.key.public_key().public_bytes(serialization.Encoding.X962,
                                                        serialization.PublicFormat.UncompressedPoint)
        spki = self.key.public_key().public_bytes(serialization.Encoding.DER,
                                                  serialization.PublicFormat.SubjectPublicKeyInfo)
        self.public_b64 = base64.b64encode(self.point if key_format == "point" else spki).decode()
        self.serial = hashlib.sha256(self.point).digest()
        self.tanr = 0
        self.sigz = 1000
        self.cert_b64 = self._certificates()

    def _certificates(self) -> str:
        root_key = ec.generate_private_key(ec.SECP384R1())
        root_name = x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "dsfv Test PKI"),
                               x509.NameAttribute(NameOID.COMMON_NAME, "dsfv Test Root")])
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        root = (x509.CertificateBuilder().subject_name(root_name).issuer_name(root_name)
                .public_key(root_key.public_key()).serial_number(1)
                .not_valid_before(now).not_valid_after(now + timedelta(days=3650))
                .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
                .sign(root_key, hashes.SHA384()))
        leaf_name = x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "dsfv Test PKI"),
                               x509.NameAttribute(NameOID.COMMON_NAME, self.serial.hex())])
        leaf = (x509.CertificateBuilder().subject_name(leaf_name).issuer_name(root_name)
                .public_key(self.key.public_key()).serial_number(2)
                .not_valid_before(now).not_valid_after(now + timedelta(days=2000))
                .sign(root_key, hashes.SHA384()))
        blob = leaf.public_bytes(serialization.Encoding.DER) + root.public_bytes(serialization.Encoding.DER)
        return base64.b64encode(blob).decode()

    def _time(self, utc: datetime) -> bytes:
        f = self.time_format
        if f == "unixTime":
            return der.tlv(0x02, der.int_content(int(utc.timestamp())))
        if f == "utcTime":
            return der.tlv(0x17, utc.strftime("%y%m%d%H%MZ").encode())
        if f == "utcTimeWithSeconds":
            return der.tlv(0x17, utc.strftime("%y%m%d%H%M%SZ").encode())
        if f == "generalizedTime":
            return der.tlv(0x18, utc.strftime("%Y%m%d%H%M%SZ").encode())
        return der.tlv(0x18, (utc.strftime("%Y%m%d%H%M%S") + f".{utc.microsecond // 1000:03d}Z").encode())

    def finish(self, client_id: str, process_type: str, process_data: str, end_utc: datetime):
        """Sign a FinishTransaction; returns (tanr, sigz, signature_b64)."""
        self.tanr += 1
        self.sigz += 2          # StartTransaction + FinishTransaction
        parts = [
            der.tlv(0x02, der.int_content(self.log_version)),
            der.oid("0.4.0.127.0.7.3.7.1.1"),
            der.tlv(0x80, b"FinishTransaction"),
            der.tlv(0x81, client_id.encode("ascii")),
            der.tlv(0x82, process_data.encode("utf-8")),
            der.tlv(0x83, process_type.encode("ascii")),
            der.tlv(0x85, der.int_content(self.tanr)),
            der.tlv(0x04, self.serial),
            der.tlv(0x30, der.oid(self.oid)),
            der.tlv(0x02, der.int_content(self.sigz)),
            self._time(end_utc),
        ]
        msg = b"".join(parts)
        sig = self.key.sign(msg, ec.ECDSA(self.hash()))
        r, s = utils.decode_dss_signature(sig)
        n = (self.key.curve.key_size + 7) // 8
        plain = r.to_bytes(n, "big") + s.to_bytes(n, "big")
        return self.tanr, self.sigz, base64.b64encode(plain).decode()


def tse_time(dt_utc: datetime) -> str:
    return dt_utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt_utc.microsecond // 1000:03d}Z"


def generate(out_dir: str, days: int = 3, receipts_per_day: int = 8, seed: int = 7, curve="brainpoolP384r1",
             algo="ecdsa-plain-SHA384", time_format="unixTime", log_version=2, key_format="point",
             terminal=True, foreign=True, given_pd=True, version_label="2.4", start=date(2026, 1, 5),
             kasse_id="KASSE-01", register_serial="CUKCUK-POS-0001", bestellung=False,
             pd_amounts="gross") -> dict:
    rnd = random.Random(seed)
    os.makedirs(out_dir, exist_ok=True)
    schema = load_schema()
    tse = SoftTSE(curve, algo, time_format, log_version, key_format)
    rows = {name: [] for name in schema.files}
    term_serial = "CUKCUK-TAB-0002"
    bon_counter = 0
    meta = {"closings": 0, "receipts": 0, "lines": 0, "signatures": 0}

    for d in range(days):
        day = start + timedelta(days=d)
        znr = d + 1
        erst = datetime(day.year, day.month, day.day, 23, 30, 0, tzinfo=BERLIN).isoformat()
        key = [kasse_id, erst, str(znr)]
        totals_vat = {}               # ust -> [brutto, netto, ust]
        pay_tot = {}                  # (typ, name) -> base amount
        cash_cur = {}                 # currency -> amount in that currency
        first_bon = last_bon = None
        n_receipts = receipts_per_day
        for i in range(n_receipts):
            bon_counter += 1
            bon_id = f"B{bon_counter:06d}"
            first_bon = first_bon or bon_id
            last_bon = bon_id
            start_local = datetime(day.year, day.month, day.day, 11, 0, tzinfo=BERLIN) + timedelta(minutes=17 * i)
            end_local = start_local + timedelta(minutes=rnd.randint(5, 50), seconds=rnd.randint(0, 59))
            use_terminal = terminal and i % 3 == 2
            client_id = term_serial if use_terminal else register_serial
            # lines
            nlines = rnd.randint(1, 4)
            vat = {}
            for pos in range(1, nlines + 1):
                name, price, ust = MENU[rnd.randrange(len(MENU))]
                qty = rnd.randint(1, 3)
                brutto = price * qty
                netto = net_of(brutto, RATES[ust])
                rows["lines.csv"].append(key + [bon_id, str(pos), "", name, "", "Umsatz", "", "1", "0", "0",
                                                f"A{ust}{pos}", "", str(ust), "Speisen" if ust == 2 else "Getränke",
                                                f"{qty}.000", "1.000", "Stück", money(price)])
                rows["lines_vat.csv"].append(key + [bon_id, str(pos), str(ust), money(brutto), money(netto),
                                                    money(brutto - netto)])
                pn = net_of(price, RATES[ust])
                rows["itemamounts.csv"].append(key + [bon_id, str(pos), "base_amount", str(ust), money(price),
                                                      money(pn), money(price - pn)])
                v = vat.setdefault(ust, [0, 0, 0])
                v[0] += brutto
                v[1] += netto
                v[2] += brutto - netto
                meta["lines"] += 1
            total = sum(v[0] for v in vat.values())
            for ust in sorted(vat):
                b, n, u = vat[ust]
                rows["transactions_vat.csv"].append(key + [bon_id, str(ust), money(b), money(n), money(u)])
                t = totals_vat.setdefault(ust, [0, 0, 0])
                t[0] += b
                t[1] += n
                t[2] += u
            # payments
            pays = []                                   # (typ, name, cur, cur_amt, base_amt)
            if foreign and i % 4 == 1 and total > 1000:
                chf_base = 1000                          # 10.00 EUR paid with 9.40 CHF
                pays.append(("Bar", "Bargeld CHF", "CHF", 940, chf_base))
                pays.append(("Bar", "Bargeld", "", None, total - chf_base))
            elif i % 2 == 0:
                pays.append(("Bar", "Bargeld", "", None, total))
            else:
                pays.append(("ECKarte", "EC-Karte", "", None, total))
            for typ, pname, cur, cur_amt, base_amt in pays:
                rows["datapayment.csv"].append(key + [bon_id, typ, pname, cur, money(cur_amt) if cur_amt is not None else "",
                                                      money(base_amt)])
                pay_tot[(typ, pname)] = pay_tot.get((typ, pname), 0) + base_amt
                if typ == "Bar":
                    cash_cur[cur or "EUR"] = cash_cur.get(cur or "EUR", 0) + (cur_amt if cur else base_amt)
            # processData (independent formatting, Anhang I)
            j = 1 if pd_amounts == "net" else 0         # "net" imitates older POS versions seen in real exports
            c5 = [vat.get(1, [0, 0])[j], vat.get(2, [0, 0])[j], 0, 0, 0]
            agg = {}
            for typ, _, cur, cur_amt, base_amt in pays:
                kind = "Bar" if typ == "Bar" else "Unbar"
                agg[(kind, cur)] = agg.get((kind, cur), 0) + (cur_amt if cur else base_amt)
            order = sorted(agg, key=lambda k: (k[0] != "Bar", k[1] != "", k[1]))
            zahl = "_".join(f"{money(agg[k])}:{k[0]}" + (f":{k[1]}" if k[1] else "") for k in order if agg[k] != 0)
            pd = "Beleg^" + "_".join(money(x) for x in c5) + "^" + zahl
            end_utc = end_local.astimezone(timezone.utc).replace(microsecond=rnd.randint(0, 999) * 1000)
            tanr, sigz, sig = tse.finish(client_id, "Kassenbeleg-V1", pd, end_utc)
            meta["signatures"] += 1
            rows["transactions.csv"].append(key + [bon_id, str(bon_counter), "Beleg", "", "T1" if use_terminal else "",
                                                   "0", start_local.isoformat(), end_local.isoformat(),
                                                   "U1", "Lan", money(total)] + [""] * 8 + [""])
            rows["transactions_tse.csv"].append(key + [bon_id, "1", str(tanr),
                                                       tse_time(start_local.astimezone(timezone.utc)),
                                                       tse_time(end_utc), "Kassenbeleg-V1", str(sigz), sig, "",
                                                       pd if given_pd else ""])
            rows["allocation_groups.csv"].append(key + [bon_id, f"Tisch {i % 6 + 1}"])
            meta["receipts"] += 1

        # Z module
        z_total = sum(pay_tot.values())
        z_bar = sum(v for (typ, _), v in pay_tot.items() if typ == "Bar")
        rows["cashpointclosing.csv"].append(key + [day.isoformat(), version_label, first_bon or "", last_bon or "",
                                                   "Nhà hàng Hoa Sen GmbH", "Hauptstraße 1", "10115", "Berlin", "DEU",
                                                   "30/123/45678", "DE123456789", money(z_total), money(z_bar)])
        rows["location.csv"].append(key + ["Hoa Sen", "Hauptstraße 1", "10115", "Berlin", "DEU", "DE123456789"])
        rows["cashregister.csv"].append(key + ["CUKCUK POS SYSTEM", "Varipos 250", register_serial, "CUKCUK",
                                               "R106.1.1.2", "EUR", "0"])
        if terminal:
            rows["slaves.csv"].append(key + ["T1", "Sunmi", "T2s", term_serial, "CUKCUK", "R106.1.1.2"])
        rows["vat.csv"].append(key + ["1", "19.00", "Regelsteuersatz"])
        rows["vat.csv"].append(key + ["2", "7.00", "Ermäßigter Steuersatz"])
        cert = tse.cert_b64
        cparts = [cert[i:i + 1000] for i in range(0, len(cert), 1000)] or [""]
        while len(cparts) < 2:
            cparts.append("")
        rows["tse.csv"].append(key + ["1", tse.serial.hex(), tse.algo, tse.time_format, "UTF-8", tse.public_b64]
                               + cparts)
        for ust in sorted(totals_vat):
            b, n, u = totals_vat[ust]
            rows["businesscases.csv"].append(key + ["Umsatz", "", "0", str(ust), money(b), money(n), money(u)])
        for (typ, pname), v in sorted(pay_tot.items()):
            rows["payment.csv"].append(key + [typ, pname, money(v)])
        for cur, v in sorted(cash_cur.items()):
            rows["cash_per_currency.csv"].append(key + [cur, money(v)])
        meta["closings"] += 1

    # header: tse.csv may need certificate parts III, IV, ...
    n_cert = max((len(r) - 9 for r in rows["tse.csv"]), default=2)
    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
    headers = {}
    for name, fs in schema.files.items():
        cols = list(fs.fields)
        if name == "tse.csv":
            cols = cols[:9] + [f"TSE_ZERTIFIKAT_{roman[i]}" for i in range(n_cert)]
        headers[name] = cols
    for r in rows["tse.csv"]:
        r.extend([""] * (len(headers["tse.csv"]) - len(r)))
    for name in schema.files:
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter=",", quotechar='"', lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
            w.writerow(headers[name])
            for r in rows[name]:
                assert len(r) == len(headers[name]), (name, len(r), len(headers[name]), r)
                w.writerow(r)
    with open(os.path.join(out_dir, "index.xml"), "w", encoding="utf-8") as fh:
        fh.write(index_xml(schema, headers))
    meta.update({"tse_serial": tse.serial.hex(), "register_serial": register_serial, "terminal_serial": term_serial})
    return meta


def index_xml(schema, headers) -> str:
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!DOCTYPE DataSet SYSTEM "gdpdu-01-09-2004.dtd">',
           "<DataSet><Version>1.0</Version><DataSupplier><Name>dsfv synth</Name><Location>Berlin</Location>"
           "<Comment>synthetic</Comment></DataSupplier><Media><Name>DSFinV-K</Name>"]
    for name, fs in schema.files.items():
        out.append(f"<Table><URL>{name}</URL><Name>{fs.table}</Name><Description>{fs.table}</Description>"
                   "<Validity><Range><From>2</From></Range></Validity><UTF8/>"
                   "<DecimalSymbol>.</DecimalSymbol><DigitGroupingSymbol>,</DigitGroupingSymbol><VariableLength>"
                   "<ColumnDelimiter>,</ColumnDelimiter><RecordDelimiter>&#13;&#10;</RecordDelimiter>"
                   '<TextEncapsulator>"</TextEncapsulator>')
        for col in headers[name]:
            spec = fs.get(col)
            tag = "VariablePrimaryKey" if col in ("Z_KASSE_ID", "Z_ERSTELLUNG", "Z_NR") else "VariableColumn"
            if spec is not None and spec.type in ("num", "int"):
                acc = 0 if spec.type == "int" else (spec.dec if spec.dec is not None else 2)
                typ = f"<Numeric><Accuracy>{acc}</Accuracy></Numeric>"
            else:
                typ = "<AlphaNumeric/>"
            out.append(f"<{tag}><Name>{col}</Name>{typ}</{tag}>")
        out.append("</VariableLength></Table>")
    out.append("</Media></DataSet>")
    return "\n".join(out)
