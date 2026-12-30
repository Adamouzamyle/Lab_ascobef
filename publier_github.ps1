Set-Location C:\LabCom
$py = ".\venv\Scripts\python.exe"
$utf8 = New-Object System.Text.UTF8Encoding($false)

if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git n'est pas installe. Installez-le depuis https://git-scm.com/download/win puis relancez ce script." -ForegroundColor Red
    exit 1
}

$gitignore = @'
venv/
.venv/
__pycache__/
*.pyc
.env
db.sqlite3
*.dump
backups/
media/
staticfiles/
*.bak
.vscode/
setup_etape*.ps1
correction_*.ps1
'@
[System.IO.File]::WriteAllText((Join-Path (Get-Location) ".gitignore"), $gitignore, $utf8)
Write-Host "OK  .gitignore" -ForegroundColor Green

$lines = @(& $py -m pip freeze | Where-Object { $_ -notmatch "pywin32|^-e " })
[System.IO.File]::WriteAllLines((Join-Path (Get-Location) "requirements.txt"), $lines, $utf8)
Write-Host "OK  requirements.txt ($($lines.Count) paquets)" -ForegroundColor Green

if (!(Test-Path ".git")) { git init | Out-Null }
git branch -M main
if (-not (git config user.name)) { git config user.name "ASCOBEF" }
if (-not (git config user.email)) { git config user.email "ascobef@users.noreply.github.com" }

$remote = "https://github.com/Adamouzamyle/Lab_ascobef.git"
$has = git remote
if ($has -contains "origin") { git remote set-url origin $remote } else { git remote add origin $remote }

git add .
$secret = git ls-files .env
if ($secret) { Write-Host "ERREUR : .env est suivi par Git. Arret." -ForegroundColor Red; git rm --cached .env | Out-Null; exit 1 }
git commit -m "LABCOM : version complete de l'application"

git pull origin main --allow-unrelated-histories --no-edit
git push -u origin main
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Termine : le code est sur https://github.com/Adamouzamyle/Lab_ascobef" -ForegroundColor Yellow
} else {
    Write-Host "Le push a echoue : copiez le message ci-dessus et envoyez-le moi." -ForegroundColor Red
}
