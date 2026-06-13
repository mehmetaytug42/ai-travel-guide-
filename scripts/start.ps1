$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Backend = Join-Path $Root "backend"
$Logs = Join-Path $Root "logs"
$Pids = Join-Path $Root ".pids"
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$Streamlit = Join-Path $Root ".venv\Scripts\streamlit.exe"

New-Item -ItemType Directory -Force -Path $Logs, $Pids | Out-Null

function Test-Health($Url) {
  try {
    $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
    return ($response.StatusCode -eq 200 -or $response.StatusCode -eq 204)
  } catch {
    return $false
  }
}

function Stop-ProjectProcess($PidFile) {
  if (-not (Test-Path -LiteralPath $PidFile)) { return }
  $processId = [int](Get-Content -LiteralPath $PidFile -Raw)
  $children = Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq $processId }
  foreach ($child in $children) {
    Stop-Process -Id $child.ProcessId -Force -ErrorAction SilentlyContinue
  }
  Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

Write-Host "[1/5] Backend hazirlaniyor..."
Push-Location $Backend
try {
  if (-not (Test-Path -LiteralPath (Join-Path $Backend "node_modules"))) {
    npm install
  }
  if (-not (Test-Path -LiteralPath (Join-Path $Backend "build"))) {
    npm run build
  }
} finally {
  Pop-Location
}

if (-not (Test-Health "http://127.0.0.1:1337/_health")) {
  Write-Host "[2/5] Strapi baslatiliyor..."
  Stop-ProjectProcess (Join-Path $Pids "strapi.pid")
  $strapiOut = Join-Path $Logs "strapi.out.log"
  $strapiErr = Join-Path $Logs "strapi.err.log"
  $strapi = Start-Process -FilePath "npm.cmd" -ArgumentList @("run", "start") -WorkingDirectory $Backend -RedirectStandardOutput $strapiOut -RedirectStandardError $strapiErr -WindowStyle Hidden -PassThru
  Set-Content -LiteralPath (Join-Path $Pids "strapi.pid") -Value $strapi.Id

  $ready = $false
  for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Health "http://127.0.0.1:1337/_health") {
      $ready = $true
      break
    }
  }
  if (-not $ready) {
    throw "Strapi 90 saniye icinde hazir olmadi. logs/strapi.err.log dosyasini kontrol edin."
  }
} else {
  Write-Host "[2/5] Strapi zaten calisiyor."
}

Write-Host "[3/5] Python ortami hazirlaniyor..."
if (-not (Test-Path -LiteralPath $VenvPython)) {
  python -m venv (Join-Path $Root ".venv")
}
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $Root "requirements.txt")

if ($env:SKIP_SEED -ne "1") {
  Write-Host "[4/5] Otomasyon seed akisi calistiriliyor..."
  Push-Location $Root
  try {
    & $VenvPython -m automation.main
  } finally {
    Pop-Location
  }
} else {
  Write-Host "[4/5] SKIP_SEED=1 oldugu icin seed atlandi."
}

Write-Host "[5/5] Streamlit baslatiliyor..."
if (-not (Test-Health "http://127.0.0.1:8501")) {
  Stop-ProjectProcess (Join-Path $Pids "streamlit.pid")
  $streamlitOut = Join-Path $Logs "streamlit.out.log"
  $streamlitErr = Join-Path $Logs "streamlit.err.log"
  $appPath = Join-Path $Root "frontend\app.py"
  $streamlitArgs = "run `"$appPath`" --server.address 127.0.0.1 --server.port 8501"
  $streamlitProcess = Start-Process -FilePath $Streamlit -ArgumentList $streamlitArgs -WorkingDirectory $Root -RedirectStandardOutput $streamlitOut -RedirectStandardError $streamlitErr -WindowStyle Hidden -PassThru
  Set-Content -LiteralPath (Join-Path $Pids "streamlit.pid") -Value $streamlitProcess.Id
}

Write-Host ""
Write-Host "Backend:   http://127.0.0.1:1337"
Write-Host "Admin:     http://127.0.0.1:1337/admin"
Write-Host "Frontend:  http://127.0.0.1:8501"
Write-Host "Durdurmak icin: .\stop.bat"
