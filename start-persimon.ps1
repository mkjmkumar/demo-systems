# Start the customer-stack demo on Persimon. Does not touch Skill Factory on 8090.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$env:DEMO_HOST = "0.0.0.0"
$env:DEMO_PORT = "8095"

$listen = netstat -ano | Select-String -Pattern ":8095\s+.*LISTENING"
if ($listen) {
    Write-Error "Port 8095 is already listening. Stop that process first. Do not stop port 8090."
}

$python = $null
foreach ($candidate in @("py -3", "python", "python3")) {
    try {
        if ($candidate -eq "py -3") {
            & py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"
            if ($LASTEXITCODE -eq 0) { $python = "py -3"; break }
        } else {
            & $candidate -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"
            if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
        }
    } catch {
        continue
    }
}

if (-not $python) {
    Write-Error "Python 3.12 or newer is required. No packages to install."
}

Write-Host "demo-systems starting on 0.0.0.0:8095"
Write-Host "Health: http://127.0.0.1:8095/health"
Write-Host "Page:   http://127.0.0.1:8095/"
Write-Host "Skill Factory on 8090 is left alone."

if ($python -eq "py -3") {
    & py -3 server.py
} else {
    & $python server.py
}
