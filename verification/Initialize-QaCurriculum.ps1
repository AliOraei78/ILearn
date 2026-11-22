$legacyDirectory = if ($env:ILEARN_LEGACY_CURRICULUM) { $env:ILEARN_LEGACY_CURRICULUM } else { Join-Path $PSScriptRoot '../artifacts/curriculum-legacy' }
$tool = Join-Path $PSScriptRoot '../deployment/ILearn.ContentTool'
& dotnet run --project $tool -- verify-legacy $legacyDirectory *> $null
if ($LASTEXITCODE -ne 0) {
    & dotnet run --project $tool -- import-legacy $legacyDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Could not provision the QA curriculum.' }
}
