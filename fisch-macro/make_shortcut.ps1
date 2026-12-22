# Makes a "Fisch Macro" shortcut on your Desktop that opens the macro window (no terminal).
# Run once:  right-click this file -> "Run with PowerShell"
# or:        powershell -ExecutionPolicy Bypass -File make_shortcut.ps1
# -Destination puts the shortcut in another folder instead of the Desktop.
param(
    [string]$Destination = [Environment]::GetFolderPath('Desktop'),
    [string]$PythonVersion = '3.13'
)
$ErrorActionPreference = 'Stop'

$here = $PSScriptRoot
$app = Join-Path $here 'Fisch Macro.pyw'
if (-not (Test-Path -LiteralPath $app)) { throw "Can't find $app" }
if (-not (Test-Path -LiteralPath $Destination)) { throw "Folder not found: $Destination" }

# Find pythonw.exe for the Python that has the packages installed.
$target = $null
try {
    $py = @(& py "-$PythonVersion" -c 'import sys; print(sys.executable)' 2>$null)
    if ($LASTEXITCODE -eq 0 -and $py.Count -gt 0 -and $py[0]) {
        $pyw = Join-Path (Split-Path -Parent $py[0].Trim()) 'pythonw.exe'
        if (Test-Path -LiteralPath $pyw) { $target = $pyw }
    }
} catch { }
if (-not $target) {
    # Fall back to the py launcher's windowed version. It reads the "#! python3.13" line.
    $cmd = Get-Command pyw.exe -ErrorAction SilentlyContinue
    if ($cmd) { $target = $cmd.Source }
}
if (-not $target) { throw "Python $PythonVersion not found. Install it, then run this again." }

$icon = Join-Path $env:SystemRoot 'pyw.exe'
if (Test-Path -LiteralPath $icon) { $icon = "$icon,0" } else { $icon = "$env:SystemRoot\System32\shell32.dll,2" }

$lnkPath = Join-Path $Destination 'Fisch Macro.lnk'
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut($lnkPath)
$lnk.TargetPath = $target
$lnk.Arguments = '"' + $app + '"'
$lnk.WorkingDirectory = $here
$lnk.IconLocation = $icon
$lnk.Description = 'Open the Fisch macro window'
$lnk.Save()

Write-Host "Shortcut made: $lnkPath"
Write-Host "  runs: $target `"$app`""
