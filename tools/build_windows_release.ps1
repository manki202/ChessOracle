[CmdletBinding()]
param(
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonVersionOutput = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) {
    throw 'Could not determine the configured Python version.'
}
if ([version]$pythonVersionOutput.Trim() -lt [version]'3.11') {
    throw 'Python 3.11 or later is required to build ChessOracle.'
}
$versionOutput = & python -c "from chesscoach.constants import APP_VERSION; print(APP_VERSION)"
if ($LASTEXITCODE -ne 0) {
    throw 'Could not read APP_VERSION using the configured Python interpreter.'
}
$version = ($versionOutput | Out-String).Trim()
if (-not $version) {
    throw 'APP_VERSION was empty.'
}

if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path (Split-Path -Parent $repoRoot) "ChessOracle-Release-v$version"
}
$OutputDirectory = [System.IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path -LiteralPath $OutputDirectory) {
    throw "Output directory already exists. Choose a new path to avoid overwriting files: $OutputDirectory"
}

$iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $innoPaths = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
        (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
    )
    $iscc = $innoPaths | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $iscc) {
    throw 'Inno Setup 6 is required. Install it with: winget install --id JRSoftware.InnoSetup --exact --scope user'
}

$payloadRoot = Join-Path $OutputDirectory 'payload'
$tempRoot = Join-Path $env:TEMP ("ChessOracle-build-" + [Guid]::NewGuid().ToString('N'))
$venvPath = Join-Path $tempRoot 'venv'
$buildPython = Join-Path $venvPath 'Scripts\python.exe'
$smokeDist = Join-Path $tempRoot 'smoke-dist'
$smokeWork = Join-Path $tempRoot 'smoke-work'
$releaseWork = Join-Path $tempRoot 'release-work'
$smokeLog = Join-Path $tempRoot 'selftest.log'
$installerScript = Join-Path $repoRoot 'packaging\windows\ChessOracle.iss'

New-Item -ItemType Directory -Path $tempRoot | Out-Null

try {
    & python -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create an isolated build environment (exit code $LASTEXITCODE)."
    }
    & $buildPython -m pip install --disable-pip-version-check -r (Join-Path $repoRoot 'requirements.txt') 'pyinstaller==6.22.0'
    if ($LASTEXITCODE -ne 0) {
        throw "Could not install the pinned runtime and build dependencies (exit code $LASTEXITCODE)."
    }
}
catch {
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
    throw
}

New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$buildSucceeded = $false

function Invoke-PyInstallerBuild {
    param(
        [string]$DistPath,
        [string]$WorkPath,
        [switch]$Console
    )
    $consoleOption = if ($Console) { '--console' } else { '--noconsole' }
    New-Item -ItemType Directory -Force -Path $WorkPath | Out-Null
    $buildArgs = @(
        '-m', 'PyInstaller',
        '--clean', '--noconfirm', '--onedir', $consoleOption,
        '--name', 'ChessOracle',
        '--collect-all', 'chess',
        '--collect-all', 'chessvision',
        '--specpath', $WorkPath,
        '--distpath', $DistPath,
        '--workpath', $WorkPath,
        'Chess.py'
    )
    & $buildPython @buildArgs
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }
}

Push-Location $repoRoot
try {
    Write-Output 'Building temporary console version for --selftest...'
    Invoke-PyInstallerBuild -DistPath $smokeDist -WorkPath $smokeWork -Console
    $smokeExe = Join-Path $smokeDist 'ChessOracle\ChessOracle.exe'
    if (-not (Test-Path -LiteralPath $smokeExe)) {
        throw "Console test executable was not produced: $smokeExe"
    }
    & $smokeExe --selftest *> $smokeLog
    $selftestExit = $LASTEXITCODE
    Get-Content -LiteralPath $smokeLog -Tail 10
    $selftestText = Get-Content -LiteralPath $smokeLog -Raw
    if ($selftestExit -ne 0 -or $selftestText.TrimEnd() -notmatch 'ALL OK$') {
        throw "Packaged console self-test failed (exit code $selftestExit)."
    }

    Write-Output 'Building no-console release payload...'
    Invoke-PyInstallerBuild -DistPath $payloadRoot -WorkPath $releaseWork
    $releaseExe = Join-Path $payloadRoot 'ChessOracle\ChessOracle.exe'
    if (-not (Test-Path -LiteralPath $releaseExe)) {
        throw 'No-console ChessOracle executable was not produced.'
    }
    $visionModel = Get-ChildItem -LiteralPath (Join-Path $payloadRoot 'ChessOracle') -Filter 'chess_piece_classifier.onnx' -File -Recurse | Select-Object -First 1
    if (-not $visionModel) {
        throw 'PyInstaller did not include the chessvision board-recognition model.'
    }
    Copy-Item -LiteralPath (Join-Path $repoRoot 'LICENSE') -Destination (Join-Path $payloadRoot 'ChessOracle')
    Copy-Item -LiteralPath (Join-Path $repoRoot 'THIRD_PARTY_NOTICES.txt') -Destination (Join-Path $payloadRoot 'ChessOracle')
    $windowedTest = Start-Process -FilePath $releaseExe -ArgumentList '--selftest' -PassThru -WindowStyle Hidden
    if (-not $windowedTest.WaitForExit(60000)) {
        Stop-Process -Id $windowedTest.Id
        throw 'No-console executable self-test timed out.'
    }
    if ($windowedTest.ExitCode -ne 0) {
        throw "No-console executable self-test failed with exit code $($windowedTest.ExitCode)."
    }
    Write-Output 'No-console executable --selftest passed (exit 0).'

    $env:CHESSORACLE_APP_VERSION = $version
    $env:CHESSORACLE_SOURCE_DIR = Join-Path $payloadRoot 'ChessOracle'
    $env:CHESSORACLE_OUTPUT_DIR = $OutputDirectory
    try {
        & $iscc $installerScript
        if ($LASTEXITCODE -ne 0) {
            throw "Inno Setup failed with exit code $LASTEXITCODE."
        }
    }
    finally {
        Remove-Item Env:\CHESSORACLE_APP_VERSION -ErrorAction SilentlyContinue
        Remove-Item Env:\CHESSORACLE_SOURCE_DIR -ErrorAction SilentlyContinue
        Remove-Item Env:\CHESSORACLE_OUTPUT_DIR -ErrorAction SilentlyContinue
    }

    $installer = Join-Path $OutputDirectory "ChessOracle-v$version-Setup.exe"
    if (-not (Test-Path -LiteralPath $installer)) {
        throw "Installer was not produced: $installer"
    }
    Write-Output "Installer: $installer"
    Write-Output ('Installer size: {0:N1} MB' -f ((Get-Item -LiteralPath $installer).Length / 1MB))
    $buildSucceeded = $true
}
finally {
    Pop-Location
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
    if (-not $buildSucceeded -and (Test-Path -LiteralPath $OutputDirectory)) {
        Remove-Item -LiteralPath $OutputDirectory -Recurse -Force
    }
}
