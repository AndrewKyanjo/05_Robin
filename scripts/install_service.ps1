<#
.SYNOPSIS
    Install forex_bot as a Windows service using NSSM.
.DESCRIPTION
    Run this script as Administrator. It will download NSSM if not present and create a service.
#>

$ServiceName = "ForexBot"
$PythonPath = (Get-Command python).Source
$ScriptPath = Join-Path $PSScriptRoot "..\main.py"
$NssmUrl = "https://nssm.cc/release/nssm-2.24.zip"
$NssmZip = "$env:TEMP\nssm.zip"
$NssmDir = "$env:ProgramFiles\nssm"
$NssmExe = "$NssmDir\nssm.exe"

# Download NSSM if not installed
if (-not (Test-Path $NssmExe)) {
    Write-Host "Downloading NSSM..."
    Invoke-WebRequest -Uri $NssmUrl -OutFile $NssmZip
    Expand-Archive $NssmZip -DestinationPath $NssmDir
    Remove-Item $NssmZip
}

# Stop and remove existing service if any
& $NssmExe stop $ServiceName 2>$null
& $NssmExe remove $ServiceName confirm 2>$null

# Install service
& $NssmExe install $ServiceName $PythonPath $ScriptPath
& $NssmExe set $ServiceName AppDirectory (Get-Item $ScriptPath).DirectoryName
& $NssmExe set $ServiceName DisplayName "Forex Trading Bot"
& $NssmExe set $ServiceName Start SERVICE_AUTO_START
& $NssmExe set $ServiceName AppStdout "$PSScriptRoot\..\logs\service_out.log"
& $NssmExe set $ServiceName AppStderr "$PSScriptRoot\..\logs\service_err.log"
& $NssmExe start $ServiceName

Write-Host "Service $ServiceName installed and started."