# Sets project-local environment variables for the current PowerShell session
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$env:JAVA_HOME = Join-Path $ProjectRoot ".tools\jdk17"
$env:HADOOP_HOME = Join-Path $ProjectRoot ".tools\hadoop"
$env:hadoop_home_dir = $env:HADOOP_HOME
$env:PYSPARK_PYTHON = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$env:PYSPARK_DRIVER_PYTHON = $env:PYSPARK_PYTHON
$env:HADOOP_USER_NAME = "ccs4406"
$env:PATH = "$env:JAVA_HOME\bin;$env:HADOOP_HOME\bin;$ProjectRoot\.tools\mongodb\bin;$ProjectRoot\.venv\Scripts;$env:PATH"

Write-Host "[env] JAVA_HOME   = $env:JAVA_HOME" -ForegroundColor Green
Write-Host "[env] HADOOP_HOME = $env:HADOOP_HOME" -ForegroundColor Green
Write-Host "[env] PYTHON      = $env:PYSPARK_PYTHON" -ForegroundColor Green
