# Runs a DSFinV-K check: pick or drop an export, reports go to the "Reports" folder next to this tool.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Paths)
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName Microsoft.VisualBasic
$root = Split-Path -Parent $PSScriptRoot
$title = 'DSFinV-K Check'

function Show-Box($text, $icon) { [System.Windows.Forms.MessageBox]::Show($text, $title, 'OK', $icon) | Out-Null }

function Test-Dsfv($exe, $pre) {
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { return $false }
    & $exe @pre -c "import dsfv" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

# 1. Python with the checker installed
$py = $null; $pre = @()
if (Test-Dsfv 'py' @('-3')) { $py = 'py'; $pre = @('-3') }
elseif (Test-Dsfv 'python' @()) { $py = 'python'; $pre = @() }
if (-not $py) {
    Show-Box "Công cụ chưa được cài. Hãy chạy ""Install (run once)"" trước.`nThe checker is not installed yet. Run ""Install (run once)"" first." 'Warning'
    exit 1
}

# 2. The export: dropped on the launcher, or chosen in a dialog
$path = $null
if ($Paths -and $Paths.Count -gt 0) { $path = $Paths[0] }
if (-not $path) {
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = 'Chọn bản xuất DSFinV-K: file .zip, hoặc file index.xml trong thư mục / Choose the export: the .zip, or index.xml inside the folder'
    $dlg.Filter = 'DSFinV-K (*.zip;*.tar;index.xml)|*.zip;*.tar;index.xml|All files (*.*)|*.*'
    if ($dlg.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { exit 0 }
    $path = $dlg.FileName
}
if (-not (Test-Path -LiteralPath $path)) { Show-Box "Không tìm thấy / Not found:`n$path" 'Error'; exit 1 }
$item = Get-Item -LiteralPath $path
if (-not $item.PSIsContainer -and $item.Extension -notin @('.zip', '.tar')) {
    $item = $item.Directory          # a file inside the export folder: check the whole folder
    $path = $item.FullName
}
if ($item.PSIsContainer) { $base = $item.Name } else { $base = [IO.Path]::GetFileNameWithoutExtension($item.Name) }
$base = ($base -replace '[\\/:*?"<>|]', '_').Trim()
if ($base.Length -gt 60) { $base = $base.Substring(0, 60) }

# 3. Optional display name
$name = [Microsoft.VisualBasic.Interaction]::InputBox(
    "Tên nhà hàng trong báo cáo (để trống = lấy từ bản xuất)`nBusiness name for the report (empty = from the export)", $title, '')

# 4. Run the check
$stamp = Get-Date -Format 'yyyy-MM-dd_HHmm'
$out = Join-Path (Join-Path $root 'Reports') "$($base)_$stamp"
$dsfvArgs = @('check', $path, '--out', $out)
if ($name -and $name.Trim()) { $dsfvArgs += @('--name', $name.Trim()) }
Write-Host ''
Write-Host "Đang kiểm tra / Checking: $path"
Write-Host 'Có thể mất vài phút với bản xuất lớn / Large exports can take a few minutes ...'
Write-Host ''
& $py @pre -m dsfv @dsfvArgs
$code = $LASTEXITCODE

if ($code -eq 3) {
    Show-Box "Không thể kiểm tra bản xuất này. Xem file log trong:`nThe export could not be checked. See the log file in:`n$out" 'Error'
    if (Test-Path -LiteralPath $out) { Invoke-Item -LiteralPath $out }
    exit 3
}

# 5. Pack the reports for sending and open them
$files = Get-ChildItem -LiteralPath $out -File | Where-Object { $_.Extension -ne '.log' }
$zip = "$out.zip"
if ($files) { Compress-Archive -LiteralPath $files.FullName -DestinationPath $zip -Force }
$report = Get-ChildItem -LiteralPath $out -Filter 'report_*_vi.html' | Select-Object -First 1
if ($report) { Invoke-Item -LiteralPath $report.FullName }
Start-Process explorer.exe -ArgumentList "/select,`"$zip`""

$verdict = @{ 0 = 'Không có lỗi / No errors'; 1 = 'Chỉ có cảnh báo / Warnings only'; 2 = 'Có lỗi / Errors found' }[$code]
Write-Host ''
Write-Host "Kết quả / Result: $verdict"
Write-Host "Báo cáo / Reports: $out"
Write-Host "Gói để gửi đi / ZIP to send: $zip"
Write-Host ''
Read-Host 'Nhấn Enter để đóng / Press Enter to close' | Out-Null
