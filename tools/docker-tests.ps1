<#
Every test (tools/run_tests.sh, as CI) on Windows through Docker. The image (tools/docker/Dockerfile) is built once.

    tools\docker-tests.ps1             everything (~1 GB download and ~5 min the first time)
    tools\docker-tests.ps1 -NoUi       without the window walk-throughs in Xvfb
    tools\docker-tests.ps1 -Rebuild    build the image again (after the Dockerfile changed)

The repository is mounted read-only and copied inside the container: the tests write nothing into the working tree,
and the program's test windows open in the container's Xvfb, not on the screen.
#>
param([switch]$NoUi, [switch]$Rebuild)

$repo = Split-Path -Parent $PSScriptRoot
$image = 'mss-tests'
$have = docker images -q $image
if ($Rebuild -or -not $have) {
    docker build -t $image (Join-Path $PSScriptRoot 'docker')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
$testArgs = @()
if ($NoUi) { $testArgs += '--no-ui' }
docker run --rm -v "${repo}:/src:ro" $image bash /src/tools/docker/run.sh @testArgs
exit $LASTEXITCODE
