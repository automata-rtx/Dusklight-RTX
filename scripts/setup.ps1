#requires -Version 7.0
[CmdletBinding()]
param([ValidateRange(1,16)][int] $Jobs = 4)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    # Full history for the two projects we edit. Git checks out the recorded
    # commits even if the development branches have moved on.
    git -c core.longpaths=true submodule update --init --checkout --jobs $Jobs -- projects
    if ($LASTEXITCODE) { throw 'Project checkout failed. Check network access and local changes before retrying.' }

    git -c core.longpaths=true submodule update --init --checkout --recursive --depth 1 --jobs $Jobs
    if ($LASTEXITCODE) { throw 'Dependency checkout failed. Rerun setup after resolving the Git error above.' }

    & "$PSScriptRoot/validate.ps1"
} finally {
    Pop-Location
}
