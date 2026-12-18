$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
    $pythonExe = $venvPython
    Write-Host "Using project virtual environment."
}
else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue

    if (-not $pythonCommand) {
        throw "Python was not found in the project virtual environment or PATH."
    }

    $pythonExe = $pythonCommand.Source
    Write-Host "Using Python from PATH."
}

Write-Host "Using project Python:"
& $pythonExe --version

Write-Host "Installing build dependencies..."
& $pythonExe -m pip install -r requirements-build.txt

if ($LASTEXITCODE -ne 0) {
    throw "Build dependency installation failed with exit code $LASTEXITCODE."
}

Write-Host "Building JERVIS-X.exe..."
& $pythonExe -m PyInstaller `
    --clean `
    --noconfirm `
    --name JERVIS-X `
    --onefile `
    main.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
}

$exePath = Join-Path $projectRoot "dist\JERVIS-X.exe"

if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) {
    throw "Build failed: JERVIS-X.exe was not created."
}

if ((Get-Item -LiteralPath $exePath).Length -le 0) {
    throw "Build failed: JERVIS-X.exe is empty."
}

$zipPath = Join-Path $projectRoot "dist\JERVIS-X-Windows.zip"
$checksumPath = "$zipPath.sha256"

Write-Host "Creating Windows ZIP..."
Compress-Archive `
    -Path $exePath, "README.md", "LICENSE" `
    -DestinationPath $zipPath `
    -Force

if (-not (Test-Path -LiteralPath $zipPath -PathType Leaf)) {
    throw "Packaging failed: ZIP file was not created."
}

if ((Get-Item -LiteralPath $zipPath).Length -le 0) {
    throw "Packaging failed: ZIP file is empty."
}

$hash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash
$checksumLine = "$hash  JERVIS-X-Windows.zip"

[System.IO.File]::WriteAllText(
    $checksumPath,
    "$checksumLine`r`n",
    [System.Text.Encoding]::ASCII
)

if (-not (Test-Path -LiteralPath $checksumPath -PathType Leaf)) {
    throw "Checksum file was not created."
}

$storedChecksum = (Get-Content -LiteralPath $checksumPath -Raw).Trim()
$verifiedHash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash

if ($storedChecksum -ne $checksumLine -or $verifiedHash -ne $hash) {
    throw "Checksum verification failed."
}

Write-Host ""
Write-Host "Build complete:"
Write-Host $zipPath
Write-Host $checksumPath
Write-Host "SHA-256: $hash"
