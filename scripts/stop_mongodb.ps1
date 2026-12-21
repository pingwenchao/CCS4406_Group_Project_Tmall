# Cleanly stops the project-local MongoDB 7.0 server
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Mongosh = Get-Command mongosh -ErrorAction SilentlyContinue

if ($Mongosh) {
    try {
        & $Mongosh.Source "mongodb://127.0.0.1:27017/admin" --quiet --eval "db.shutdownServer({force: false})" 2>$null | Out-Null
        Write-Host "[mongodb] Sent graceful shutdown command via mongosh." -ForegroundColor Green
        Start-Sleep -Seconds 2
    } catch {
        # fall back to process stop
    }
}

$procs = Get-Process -Name "mongod" -ErrorAction SilentlyContinue
if ($procs) {
    $procs | Stop-Process -Force
    Write-Host "[mongodb] Stopped remaining mongod process(es)." -ForegroundColor Yellow
} else {
    Write-Host "[mongodb] No running mongod process." -ForegroundColor Green
}
