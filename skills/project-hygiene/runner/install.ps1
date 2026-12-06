$ErrorActionPreference = 'Stop'
$skills = Split-Path (Split-Path $PSScriptRoot)
foreach ($agent in '.agents', '.claude') {
    $folder = Join-Path $HOME "$agent/skills"
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    foreach ($name in 'project-hygiene', 'setup-project-hygiene') {
        $source = Join-Path $skills $name
        $link = Join-Path $folder $name
        if (Test-Path -LiteralPath $link) {
            $target = (Get-Item -LiteralPath $link).ResolveLinkTarget($true)
            if (!$target -or $target.FullName -ne (Resolve-Path $source).Path) {
                throw "Existing skill conflicts with shared installation at $link"
            }
        } else {
            New-Item -ItemType Junction -Path $link -Target $source | Out-Null
        }
    }
}
python -I -B "$PSScriptRoot/install_hooks.py"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Review Check shared project hygiene in Codex /hooks. Restart Claude Code.'
