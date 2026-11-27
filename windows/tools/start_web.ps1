# Starts the checker in the browser (this PC only). Closing this window stops it and deletes all uploads.
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$title = 'DSFinV-K Check'
$Host.UI.RawUI.WindowTitle = "$title - đóng cửa sổ này để dừng / close this window to stop"

function Test-Dsfv($exe, $pre) {
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { return $false }
    & $exe @pre -c "import dsfv.web" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

$py = $null; $pre = @()
if (Test-Dsfv 'py' @('-3')) { $py = 'py'; $pre = @('-3') }
elseif (Test-Dsfv 'python' @()) { $py = 'python'; $pre = @() }
if (-not $py) {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show(
        "Công cụ chưa được cài hoặc đã cũ. Hãy chạy ""Install (run once)"".`nThe checker is not installed or is too old. Run ""Install (run once)"".",
        $title, 'OK', 'Warning') | Out-Null
    exit 1
}

& $py @pre -m dsfv serve
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Có lỗi, xem nội dung phía trên / Something went wrong, see above."
    Read-Host "Nhấn Enter để đóng / Press Enter to close"
}
