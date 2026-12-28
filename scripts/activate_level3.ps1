# Preview by default. Installation is offline, gated and limited to a new export.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('postgres','httpx','supabase','ollama','mqtt','websocket','redis','twin','openusd')]
    [string[]]$Resources,
    [string]$Destination,
    [switch]$ApprovedExport,
    [switch]$ApprovedInstall,
    [string]$Wheelhouse
)
$ErrorActionPreference = 'Stop'
if ($ApprovedExport.IsPresent -ne [bool]$Destination) { throw 'Export requires approval and a fresh destination.' }
if ($ApprovedInstall.IsPresent -ne [bool]$Wheelhouse -or ($ApprovedInstall -and !$ApprovedExport)) {
    throw 'Installation requires separate approval, an approved export and local wheels.'
}
$arguments = @('-m','integrations.level3.activate') + $Resources
if ($ApprovedExport) {
    $target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
    if ($target.StartsWith('\\') -or (Test-Path -LiteralPath $target)) { throw 'Use a new local path.' }
    $arguments += @('--approved-export','--destination',$target)
}
if ($ApprovedInstall) {
    $wheels = (Resolve-Path -LiteralPath $Wheelhouse).ProviderPath
    if ($wheels.StartsWith('\\') -or !(Test-Path -LiteralPath $wheels -PathType Container)) {
        throw 'Use a trusted local wheel directory.'
    }
    python -c "import platform,sys; sys.exit(int(not (sys.platform=='win32' and platform.machine()=='AMD64' and sys.implementation.name=='cpython' and (3,11,3)<=sys.version_info<(3,12))))"
    if ($LASTEXITCODE) { throw 'Wheel pins require CPython 3.11.3+ within 3.11 on Windows x64.' }
}
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    python @arguments
    if ($LASTEXITCODE) { throw 'Resource selection or export failed.' }
    if ($ApprovedInstall) {
        $lockfile = Join-Path $target 'requirements.lock'
        if ((Get-Item -LiteralPath $lockfile).Length -eq 0) { return }
        $environment = Join-Path $target '.venv'
        if (Test-Path -LiteralPath $environment) { throw 'Environment already exists.' }
        python -m venv $environment
        if ($LASTEXITCODE) { throw 'Environment creation failed.' }
        $interpreter = Join-Path $environment 'Scripts\python.exe'
        & $interpreter -m pip --isolated --disable-pip-version-check install --no-index --no-deps --only-binary=:all: --require-hashes --find-links $wheels -r $lockfile
        if ($LASTEXITCODE) { throw 'Offline install failed. Preserve the partial export for inspection.' }
        & $interpreter -m pip --isolated check
        if ($LASTEXITCODE) { throw 'Dependency conflict in the new environment.' }
    }
} finally {
    Pop-Location
}
