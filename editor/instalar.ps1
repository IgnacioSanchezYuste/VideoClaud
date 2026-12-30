# Deja un Windows listo para VideoClaud. Se puede repetir: solo instala lo que falte.
param([switch]$SinClaude, [switch]$SinVoz)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$raiz = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $raiz
$es = (Get-UICulture).TwoLetterISOLanguageName -eq 'es'
function D($a, $b) { if ($es) { $a } else { $b } }
# El nombre y con qué se abre: los del programa o, si va dentro del repositorio de alguien, los suyos
$app = (Get-Content editor\producto.json -Raw -Encoding UTF8 | ConvertFrom-Json).nombre; $abre = $app; $icono = 'editor\estudio\web\icono.ico'
if (Test-Path sitio.json) { $x = Get-Content sitio.json -Raw -Encoding UTF8 | ConvertFrom-Json; if ($x.nombre) { $app = $x.nombre }; if ($x.lanza) { $abre = $x.lanza }; if ($x.ico) { $icono = $x.ico } }

function Refresca {
  $env:Path = @([Environment]::GetEnvironmentVariable('Path', 'Machine'), [Environment]::GetEnvironmentVariable('Path', 'User'), "$env:LOCALAPPDATA\Microsoft\WinGet\Links", "$env:USERPROFILE\.local\bin") -join ';'
}
function Hay($x) { [bool](Get-Command $x -ErrorAction SilentlyContinue) }
function Pon($id, $nombre, $web, [string[]]$mas = @()) {
  Write-Host (D "Instalando $nombre..." "Installing $nombre...") -ForegroundColor Cyan
  if (-not (Hay winget)) { throw (D "Falta $nombre. Instálalo desde $web y vuelve a abrir $abre.cmd." "$nombre is missing. Install it from $web and open $abre.cmd again.") }
  & winget install -e --id $id --silent --accept-source-agreements --accept-package-agreements --disable-interactivity @mas | Out-Host
  Refresca
}
# «python» puede ser el atajo a la tienda de Windows, que no es Python: hay que preguntarle la versión. Con uno más nuevo que
# 3.$hasta se puede trabajar, pero aún no existen todas las piezas (la que recorta a las personas, la de las fotos de iPhone)
$ultimo = 14
function BuscaPython([int]$hasta = 99) {
  # sin comillas dobles dentro: PowerShell 5 se las come
  foreach ($p in @(@('py', '-3.13'), @("$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"), @('py', '-3.12'), @('py', '-3.14'), @('py', '-3.11'), @('py', '-3.10'), @('py', '-3'), @('python'), @('python3'))) {
    $exe = (Get-Command $p[0] -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if (-not $exe) { continue }
    try {
      $resto = @($p | Select-Object -Skip 1) + @('-c', "import sys; print(sys.executable) if (3, 10) <= sys.version_info[:2] <= (3, $hasta) else None")
      $r = & $exe $resto 2>$null | Select-Object -Last 1
      if ($r -and (Test-Path "$r".Trim())) { return "$r".Trim() }
    } catch { }
  }
}
function Sirve($exe) { try { & $exe -c "import sys; sys.exit(sys.version_info[:2] > (3, $ultimo))" 2>$null; $LASTEXITCODE -eq 0 } catch { $false } }
function NodeBueno {
  if (-not (Hay node)) { return $false }
  try { [int]((& node --version) -replace '^v(\d+).*', '$1') -ge 20 } catch { $false }
}

try {
  Write-Host (D "Preparando $app. La primera vez tarda unos minutos; Windows puede pedirte permiso." "Getting $app ready. The first time takes a few minutes; Windows may ask for permission.") -ForegroundColor Yellow
  Refresca
  $reinicia = D "no se ha instalado bien. Reinicia el ordenador y vuelve a abrir $abre.cmd." "was not installed properly. Restart your computer and open $abre.cmd again."
  $py = BuscaPython $ultimo
  if (-not $py) {
    try { Pon 'Python.Python.3.13' 'Python' 'https://www.python.org/downloads/' @('--scope', 'user') } catch { if (-not (BuscaPython)) { throw } }
    $py = BuscaPython $ultimo; if (-not $py) { $py = BuscaPython }
  }
  if (-not $py) { throw "Python $reinicia" }
  if (-not (NodeBueno)) { Pon 'OpenJS.NodeJS.LTS' 'Node' 'https://nodejs.org' }
  if (-not (Hay ffmpeg)) { Pon 'Gyan.FFmpeg' 'ffmpeg' 'https://www.gyan.dev/ffmpeg/builds/' }
  if (-not (Hay git)) { Pon 'Git.Git' 'Git' 'https://git-scm.com' }  # Claude Code trabaja con él en Windows
  if (-not $SinClaude -and -not (Hay claude)) { Pon 'Anthropic.ClaudeCode' 'Claude Code' 'https://claude.ai/download' }
  foreach ($x in 'node', 'ffmpeg', 'git') { if (-not (Hay $x)) { throw "$x $reinicia" } }

  Write-Host (D 'Preparando el editor...' 'Setting up the editor...') -ForegroundColor Cyan
  if ((Test-Path '.venv\Scripts\python.exe') -and (Sirve $py) -and -not (Sirve '.venv\Scripts\python.exe')) { Remove-Item .venv -Recurse -Force -ErrorAction SilentlyContinue }
  if (-not (Test-Path '.venv\Scripts\python.exe')) { & $py -m venv .venv; if ($LASTEXITCODE) { throw (D 'No se ha podido preparar Python.' 'Python could not be set up.') } }
  & .venv\Scripts\python.exe editor\instalar.py
  if ($LASTEXITCODE) { throw (D 'No se han podido bajar las piezas de Python. Mira si hay internet.' 'The Python parts could not be downloaded. Check your connection.') }
  $env:PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = '1'  # se baja debajo, solo el que hace falta
  & cmd /c "npm ci --no-audit --no-fund --loglevel=error"
  if ($LASTEXITCODE) { throw (D 'No se han podido bajar las piezas de Node. Mira si hay internet.' 'The Node parts could not be downloaded. Check your connection.') }
  Write-Host (D 'Bajando el navegador que dibuja los gráficos...' 'Downloading the browser that draws the graphics...') -ForegroundColor Cyan
  & cmd /c "node node_modules\playwright\cli.js install chromium-headless-shell"
  if ($LASTEXITCODE) { Write-Host (D 'No se ha podido bajar. Se usará Edge, que va más lento.' 'It could not be downloaded. Edge will be used, which is slower.') -ForegroundColor Yellow }

  $s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) "$app.lnk"))
  $s.TargetPath = "$raiz\$abre.cmd"; $s.WorkingDirectory = $raiz; $s.IconLocation = "$raiz\$icono"; $s.WindowStyle = 7; $s.Save()

  if (-not $SinVoz) {
    Write-Host (D 'Bajando lo que hace falta para entender lo que se dice (490 MB)...' "Downloading what's needed to understand speech (490 MB)...") -ForegroundColor Cyan
    & .venv\Scripts\python.exe editor\vc.py preparar
  }
  Copy-Item editor\requisitos.txt .venv\listo.txt -Force
  Write-Host (D "Listo. En el escritorio tienes «$app»." "All set. You'll find $app on your desktop.") -ForegroundColor Green
  exit 0
} catch {
  Write-Host "`n$($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
