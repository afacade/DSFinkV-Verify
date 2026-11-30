# Installs dsfv from the wheels in this folder (works offline) and creates a desktop shortcut.
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
Add-Type -AssemblyName System.Windows.Forms
$root = Split-Path -Parent $PSScriptRoot
$wheels = Join-Path $root 'wheels'
$title = 'SuperVerify'
$log = Join-Path $root 'install-log.txt'
try { Start-Transcript -Path $log -Force | Out-Null } catch {}

function Test-Python($exe, $pre) {
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { return $false }
    & $exe @pre -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

$py = $null; $pre = @()
if (Test-Python 'py' @('-3')) { $py = 'py'; $pre = @('-3') }
elseif (Test-Python 'python' @()) { $py = 'python'; $pre = @() }

if (-not $py) {
    [System.Windows.Forms.MessageBox]::Show(
        "Chưa có Python 3.10 trở lên trên máy này.`n`n1. Cài Python từ python.org (đánh dấu ""Add python.exe to PATH"").`n2. Chạy lại ""Install (run once)"".`n`n" +
        "Python 3.10 or newer is not installed.`n1. Install Python from python.org (tick ""Add python.exe to PATH"").`n2. Run ""Install (run once)"" again.",
        $title, 'OK', 'Warning') | Out-Null
    Start-Process 'https://www.python.org/downloads/windows/'
    exit 1
}

Write-Host "Python:" (& $py @pre --version)
Write-Host "Python path:" (& $py @pre -c "import sys; print(sys.executable)")

# pip comes with Python, but some installs leave it out ("No module named pip"): add it from Python itself.
& $py @pre -m pip --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Chưa có pip, đang thêm / pip is missing, adding it ..."
    & $py @pre -m ensurepip --upgrade --default-pip
    if ($LASTEXITCODE -ne 0) { & $py @pre -m ensurepip --upgrade --default-pip --user }
    & $py @pre -m pip --version 2>$null
    if ($LASTEXITCODE -ne 0) {
        [System.Windows.Forms.MessageBox]::Show(
            "Python trên máy này không có pip và không tự thêm được.`n`n1. Mở ""Cài đặt > Ứng dụng"", chọn Python, bấm ""Sửa đổi"" (Modify) và đánh dấu ""pip"".`n   Hoặc cài lại Python từ python.org.`n2. Chạy lại ""Install (run once)"".`n`n" +
            "Python on this PC has no pip and it could not be added.`n1. Open Settings > Apps, choose Python, click Modify and tick ""pip"",`n   or reinstall Python from python.org.`n2. Run ""Install (run once)"" again.`n`nLog: $log",
            $title, 'OK', 'Warning') | Out-Null
        exit 1
    }
}

Write-Host "Đang cài đặt / Installing ..."
& $py @pre -m pip install --disable-pip-version-check --upgrade --no-index --find-links $wheels dsfv
if ($LASTEXITCODE -ne 0) {
    Write-Host "Không có gói phù hợp ngoại tuyến, thử tải qua mạng / No offline package for this Python, trying online ..."
    & $py @pre -m pip install --disable-pip-version-check --upgrade --find-links $wheels dsfv
}
& $py @pre -m dsfv --version
if ($LASTEXITCODE -ne 0) {
    [System.Windows.Forms.MessageBox]::Show("Cài đặt không thành công. Xem cửa sổ đen để biết lỗi.`nInstallation failed - see the console window.`n`nLog: $log", $title, 'OK', 'Error') | Out-Null
    exit 1
}

try {
    $ws = New-Object -ComObject WScript.Shell
    Remove-Item (Join-Path ([Environment]::GetFolderPath('Desktop')) 'DSFinV-K Check.lnk') -ErrorAction SilentlyContinue   # old name
    $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'SuperVerify.lnk'))
    $lnk.TargetPath = Join-Path $root 'SuperVerify.bat'
    $lnk.WorkingDirectory = $root
    $ico = Join-Path $PSScriptRoot 'SuperVerify.ico'   # the SuperVerify app icon (docs/output/design.md)
    if (Test-Path $ico) { $lnk.IconLocation = "$ico,0" } else { $lnk.IconLocation = "$env:SystemRoot\System32\shell32.dll,22" }
    $lnk.Save()
    $sc = "`nĐã tạo biểu tượng ""SuperVerify"" trên Desktop.`nA ""SuperVerify"" shortcut is on the desktop."
} catch { $sc = '' }

$how = "`n`nNhấp đúp ""SuperVerify"" để mở công cụ trong trình duyệt.`nDouble-click ""SuperVerify"" to open the checker in your browser."
[System.Windows.Forms.MessageBox]::Show("Cài đặt xong. / Installed.$sc$how", $title, 'OK', 'Information') | Out-Null
