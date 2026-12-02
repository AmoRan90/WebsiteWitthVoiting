# Загрузка DropboxLab на VPS (без .venv)
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path $PSScriptRoot -Parent
$Server = "votingapp@195.133.1.33"
$RemoteDir = "~/dropbox-lab"

Write-Host "==> Создаём каталог на сервере..."
ssh $Server "mkdir -p $RemoteDir/server $RemoteDir/scripts"

$files = @(
    "requirements.txt",
    "Dockerfile",
    "docker-compose.server.yml",
    ".env.example",
    "README.md"
)

foreach ($f in $files) {
    $local = Join-Path $ProjectRoot $f
    if (-not (Test-Path $local)) { Write-Warning "Нет файла: $f"; continue }
    Write-Host "scp $f"
    scp $local "${Server}:${RemoteDir}/$f"
}

Write-Host "==> Папка app/ ..."
scp -r (Join-Path $ProjectRoot "app") "${Server}:${RemoteDir}/"

Write-Host "==> deploy.sh ..."
scp (Join-Path $ProjectRoot "server\deploy.sh") "${Server}:${RemoteDir}/server/deploy.sh"

ssh $Server "sed -i 's/\r$//' ${RemoteDir}/server/deploy.sh; chmod +x ${RemoteDir}/server/deploy.sh"

Write-Host ""
Write-Host "Готово. Дальше на сервере (SSH):"
Write-Host "  cd ~/dropbox-lab"
Write-Host "  cp .env.example .env   # ключи Dropbox + SECRET_KEY"
Write-Host "  nano .env"
Write-Host "  bash server/deploy.sh"