# SessionVault Automated Installer for Windows

$ErrorActionPreference = "Stop"
Write-Host "`n=== Installing SessionVault ===" -ForegroundColor Cyan

$sourceDir = $PSScriptRoot
$vaultDir = Join-Path $HOME ".session_vault"
$binDir = Join-Path $HOME "AppData\Local\agy\bin"
$desktopDir = [Environment]::GetFolderPath('Desktop')
$startupDir = [Environment]::GetFolderPath('Startup')

# 1. Prepare target directories
New-Item -ItemType Directory -Force -Path $vaultDir | Out-Null
New-Item -ItemType Directory -Force -Path $binDir | Out-Null

# 2. Copy core engine scripts
Write-Host "Copying core engine files to $vaultDir..." -ForegroundColor Gray
Copy-Item "$sourceDir\session_vault.py" "$vaultDir\session_vault.py" -Force
Copy-Item "$sourceDir\session_guard.py" "$vaultDir\session_guard.py" -Force
Copy-Item "$sourceDir\session_startup.py" "$vaultDir\session_startup.py" -Force
Copy-Item "$sourceDir\agy-resume.py" "$binDir\agy-resume.py" -Force

# 3. Copy bin CLI commands
Write-Host "Installing command utilities to $binDir..." -ForegroundColor Gray
Get-ChildItem -Path "$sourceDir\bin\*.cmd" | ForEach-Object {
    Copy-Item $_.FullName "$binDir\$($_.Name)" -Force
}

# 4. Create Desktop Shortcuts
Write-Host "Creating Desktop shortcuts..." -ForegroundColor Gray
$ws = New-Object -ComObject WScript.Shell

$s1 = $ws.CreateShortcut((Join-Path $desktopDir "Checkpoint Before Shutdown.lnk"))
$s1.TargetPath = (Join-Path $binDir "ssave.cmd")
$s1.WorkingDirectory = $HOME
$s1.IconLocation = "shell32.dll,259"
$s1.Description = "Select and preserve important sessions before shutdown"
$s1.Save()

$s2 = $ws.CreateShortcut((Join-Path $desktopDir "Restore Saved Work.lnk"))
$s2.TargetPath = (Join-Path $binDir "srestore.cmd")
$s2.WorkingDirectory = $HOME
$s2.IconLocation = "shell32.dll,147"
$s2.Description = "Restore saved work sessions in Windows Terminal"
$s2.Save()

# 5. Install Zero-Click Login Prompter in Startup
Write-Host "Configuring Zero-Click Windows Login Prompter..." -ForegroundColor Gray
$pythonw = "pythonw.exe"
$candidatePy = Join-Path $HOME "AppData\Local\Programs\Python\Python313\pythonw.exe"
if (Test-Path $candidatePy) { $pythonw = $candidatePy }

$s3 = $ws.CreateShortcut((Join-Path $startupDir "SessionVaultStartup.lnk"))
$s3.TargetPath = $pythonw
$s3.Arguments = "`"$vaultDir\session_startup.py`""
$s3.WorkingDirectory = $HOME
$s3.IconLocation = "shell32.dll,238"
$s3.Description = "SessionVault Zero-Click Startup Prompter & Crash Guard"
$s3.Save()

Write-Host "`nSessionVault installed successfully!" -ForegroundColor Green
Write-Host "Try running 'ssave' in your terminal or double-click 'Checkpoint Before Shutdown' on your Desktop.`n"
