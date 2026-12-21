# Starts the project-local MongoDB 7.0 server on 127.0.0.1:27017
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$MongodExe = Join-Path $ProjectRoot ".tools\mongodb\bin\mongod.exe"
$DbPath = Join-Path $ProjectRoot "data\mongodb_data"
$LogFile = Join-Path $ProjectRoot "outputs\logs\mongod.log"

if (-not (Test-Path $MongodExe)) {
    Write-Error "mongod.exe not found at $MongodExe"
    exit 1
}

New-Item -ItemType Directory -Force -Path $DbPath | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogFile) | Out-Null

# Check if already listening on 27017
$tcp = New-Object System.Net.Sockets.TcpClient
try {
    $tcp.Connect("127.0.0.1", 27017)
    $tcp.Close()
    Write-Host "[mongodb] Already running on 127.0.0.1:27017" -ForegroundColor Yellow
    exit 0
} catch {
    # Not running yet
}

$args = @(
    "--dbpath", "`"$DbPath`"",
    "--bind_ip", "127.0.0.1",
    "--port", "27017",
    "--logpath", "`"$LogFile`"",
    "--logappend"
)

$proc = Start-Process -FilePath $MongodExe -ArgumentList $args -WindowStyle Hidden -PassThru
Write-Host "[mongodb] Starting mongod (PID $($proc.Id))..." -ForegroundColor Cyan

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    $check = New-Object System.Net.Sockets.TcpClient
    try {
        $check.Connect("127.0.0.1", 27017)
        $check.Close()
        Write-Host "[mongodb] Ready on 127.0.0.1:27017 (PID $($proc.Id))" -ForegroundColor Green
        exit 0
    } catch {
        # keep waiting
    }
}

Write-Error "[mongodb] Failed to start within 30 seconds. Check $LogFile"
exit 1
