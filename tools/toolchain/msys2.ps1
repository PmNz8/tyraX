# Use the same MSYS2 tools whether the build starts in the editor or PowerShell.
function Find-TyraXMsys2 {
    if ($env:TYRAX_MSYS2_ROOT) {
        $roots = @($env:TYRAX_MSYS2_ROOT)
    } else {
        $roots = @(
            (Join-Path $PSScriptRoot '../../.tyrax-tools/msys64'),
            (Join-Path $env:SystemDrive '/msys64')
        )
    }
    foreach ($root in $roots) {
        if (Test-Path -LiteralPath (Join-Path $root 'usr/bin/bash.exe') -PathType Leaf) {
            return (Resolve-Path -LiteralPath $root).Path
        }
    }
}

function Invoke-TyraXToolchainScript {
    param([string]$Script, [string[]]$Paths = @(), [string[]]$Options = @())

    $msys = Find-TyraXMsys2
    if (-not $msys) {
        throw 'MSYS2 was not found. Install it from https://www.msys2.org/ or set TYRAX_MSYS2_ROOT to its installation directory.'
    }
    $cygpath = Join-Path $msys 'usr/bin/cygpath.exe'
    $pathsForBash = @(foreach ($path in (@((Join-Path $PSScriptRoot $Script)) + $Paths)) {
        $fullPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($path)
        $translated = & $cygpath -au -- $fullPath
        if ($LASTEXITCODE -ne 0 -or -not $translated) {
            throw "Could not translate path for MSYS2: $path"
        }
        $translated
    })

    $savedEnvironment = @{}
    $environment = @{ MSYSTEM = 'MSYS'; MSYS2_PATH_TYPE = 'strict'; CHERE_INVOKING = '1' }
    try {
        foreach ($name in $environment.Keys) {
            $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name)
            [Environment]::SetEnvironmentVariable($name, $environment[$name])
        }
        & (Join-Path $msys 'usr/bin/bash.exe') --login @pathsForBash @Options
        if ($LASTEXITCODE -ne 0) {
            throw "TyraX $Script failed ($LASTEXITCODE)."
        }
    } finally {
        foreach ($name in $savedEnvironment.Keys) {
            [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name])
        }
    }
}
