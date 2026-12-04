# Démarrage de Maison avec Windows (session de l'utilisateur, sans fenêtre).
#   .\demarrage_windows.ps1            -> ajoute l'entrée « Maison » au démarrage
#   .\demarrage_windows.ps1 -Retirer   -> la retire
# Pas besoin des droits administrateur (clé HKCU\...\Run). Une seule instance : si Maison
# tourne déjà, la seconde s'arrête d'elle-même (port déjà pris).
param([switch]$Retirer)

$cle = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
# Windows 11 ne lance que les applications de démarrage marquées « activées » ici (comme
# Gestionnaire des tâches → Applications de démarrage) : sans cette entrée, Maison était sauté
# (constaté au redémarrage du 04/12/2026). 02 00… = activée.
$approuve = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
if ($Retirer) {
    Remove-ItemProperty -Path $cle -Name "Maison" -ErrorAction SilentlyContinue
    Remove-ItemProperty -Path $approuve -Name "Maison" -ErrorAction SilentlyContinue
    Write-Host "Maison ne démarrera plus avec Windows."
    return
}
$pythonw = Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe"
$script = Join-Path $PSScriptRoot "demarrer_maison.pyw"
if (-not (Test-Path $pythonw)) { throw "Introuvable : $pythonw (lancez d'abord installer.ps1)" }
Set-ItemProperty -Path $cle -Name "Maison" -Value "`"$pythonw`" `"$script`""
if (-not (Test-Path $approuve)) { New-Item -Path $approuve -Force | Out-Null }
Set-ItemProperty -Path $approuve -Name "Maison" -Type Binary -Value ([byte[]](2,0,0,0,0,0,0,0,0,0,0,0))
Write-Host "Maison démarrera avec Windows : $((Get-ItemProperty $cle).Maison)"
