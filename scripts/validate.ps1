#requires -Version 7.0
[CmdletBinding()]
param([switch] $Published)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot

function Read-GitOutput {
    param([string] $Directory, [string[]] $Arguments)
    $result = git -C $Directory @Arguments
    if ($LASTEXITCODE) { throw "Git failed in $Directory ($Arguments)" }
    $result
}

function Test-GuideLinks {
    $files = @('README.md','AGENTS.md') + @(Get-ChildItem docs -Filter *.md -File -Recurse | ForEach-Object FullName)
    $count = 0
    $broken = @()
    foreach ($file in $files) {
        $source = Get-Item -LiteralPath $file
        $content = Get-Content -Raw -LiteralPath $source.FullName
        foreach ($match in [regex]::Matches($content, '\]\(([^)\s]+)\)')) {
            $url = $match.Groups[1].Value
            if ($url -match '^(?:https?:|mailto:)') { continue }
            $path, $anchor = $url -split '#', 2
            $target = if ($path) { Join-Path $source.DirectoryName ([uri]::UnescapeDataString($path)) } else { $source.FullName }
            $count++
            if (!(Test-Path -LiteralPath $target -PathType Leaf)) {
                $broken += "$file -> $url"
            } elseif ($anchor) {
                $slugs = foreach ($line in (Get-Content -LiteralPath $target)) {
                    if ($line -match '^#{1,6}\s+(.+)$') {
                        $Matches[1].Trim().ToLowerInvariant() -replace '[^\p{L}\p{N}_ -]', '' -replace ' ', '-'
                    }
                }
                if ($anchor -notin $slugs) { $broken += "$file -> $url" }
            }
        }
    }
    if ($broken) { throw ("Broken documentation links:`n" + ($broken -join "`n")) }
    Write-Host "$count local documentation links checked."
}

Push-Location $root
try {
    $pins = @(Read-GitOutput $root @('submodule','status','--recursive'))
    $bad = @($pins | Where-Object { $_ -notmatch '^ [a-f0-9]{40} ' })
    if (!$pins.Count -or $bad) {
        throw "Missing, conflicting or mismatched pins. Review local work before running setup.`n$($bad -join "`n")"
    }
    foreach ($entry in @(
        @('.', 'projects/dusklight', 'automata-rtx/dusklight'),
        @('projects/dusklight', 'extern/aurora', 'automata-rtx/aurora'),
        @('projects/dusklight', 'extern/borealis', 'encounter/borealis'),
        @('.', 'projects/dxvk-remix', 'automata-rtx/dxvk-remix'),
        @('.', 'references/tp', 'zeldaret/tp'),
        @('.', 'references/dusklight-mods', 'automata-rtx/dusklight-mods')
    )) {
        $parent, $child, $repo = $entry
        $module = Join-Path $parent $child
        $url = Read-GitOutput $parent @('config','-f','.gitmodules','--get',"submodule.$child.url")
        if ($url -ne "https://github.com/$repo.git") { throw "Unexpected source for $module ($url)" }
        $pin = Read-GitOutput $parent @('rev-parse',":$child")
        $actual = Read-GitOutput $module @('rev-parse','HEAD')
        if ($pin -ne $actual) { throw "Wrong checkout for $module" }
        if ($Published -and $module -notmatch 'references' -and $repo.StartsWith('automata-rtx/')) {
            $branch = Read-GitOutput $parent @('config','-f','.gitmodules','--get',"submodule.$child.branch")
            $remote = Read-GitOutput $root @('ls-remote','--exit-code',$url,"refs/heads/$branch")
            if (($remote -split '\s+')[0] -ne $pin) { throw "$module differs from the published tip of $branch" }
        }
        Write-Host "$($pin.Substring(0,12))  $module"
    }
    Write-Host "$($pins.Count) recursive submodule pins checked against the index."
    Test-GuideLinks
    $changes = Read-GitOutput $root @('status','--porcelain','--ignore-submodules=none')
    if ($changes) { Write-Warning "Local changes present. Inspect git status before publishing." }
} finally {
    Pop-Location
}
