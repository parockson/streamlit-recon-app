# PowerShell script to activate the virtual environment for the Streamlit app
# Assumes the venv directory is named 'venv' and located in the project root.
# Run this script from the project root:
#   .\activate_venv.ps1
# If you get an execution‑policy error, run:
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
# Then re‑run the script.

$venvPath = Join-Path -Path (Get-Location) -ChildPath "venv"
$activateScript = Join-Path -Path $venvPath -ChildPath "Scripts\Activate.ps1"
if (Test-Path $activateScript) {
    Write-Host "Activating virtual environment…"
    & $activateScript
} else {
    Write-Error "Virtual environment not found at $venvPath. Create it first with `python -m venv venv`."
}
