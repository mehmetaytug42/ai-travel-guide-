$ErrorActionPreference = "SilentlyContinue"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Pids = Join-Path $Root ".pids"

function Stop-Tree($ProcessId) {
  $children = Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq $ProcessId }
  foreach ($child in $children) {
    Stop-Tree $child.ProcessId
  }
  Stop-Process -Id $ProcessId -Force
}

foreach ($name in @("streamlit.pid", "strapi.pid")) {
  $file = Join-Path $Pids $name
  if (Test-Path -LiteralPath $file) {
    $processId = [int](Get-Content -LiteralPath $file -Raw)
    Stop-Tree $processId
    Remove-Item -LiteralPath $file -Force
    Write-Host "Durduruldu: $name"
  }
}

$projectProcesses = Get-CimInstance Win32_Process | Where-Object {
  ($_.Name -eq "node.exe" -or $_.Name -eq "python.exe" -or $_.Name -eq "streamlit.exe") -and
  $_.CommandLine -like "*ai-travel-guide*"
}
foreach ($process in $projectProcesses) {
  Stop-Tree $process.ProcessId
}

Write-Host "Proje prosesleri kapatildi."
