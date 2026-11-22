$ErrorActionPreference = 'Stop'
$legacy = if ($env:ILEARN_LEGACY_CURRICULUM) { $env:ILEARN_LEGACY_CURRICULUM } else { Join-Path $PSScriptRoot '../artifacts/curriculum-legacy' }
$examples = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $legacy 'study-foundations.json') | ConvertFrom-Json
if ($examples.Count -lt 4) { throw 'Expected at least four study examples.' }

$index = 0
foreach ($match in $examples) {
    $id = $match.Id
    $code = $match.Example
    $expected = $match.Output
    if ($id.StartsWith('sql-')) {
        $actual = ($code | sqlite3 -batch -noheader ':memory:') -join "`n"
        if ($LASTEXITCODE -ne 0) { throw "SQLite failed for $id" }
    } else {
        $type = "StudyExample$index"
        Add-Type -TypeDefinition @"
using System;
public static class $type
{
    public static void Run()
    {
$code
    }
}
"@
        $console = [Console]::Out
        $writer = [IO.StringWriter]::new()
        try {
            [Console]::SetOut($writer)
            ([type]$type)::Run()
            $actual = $writer.ToString().Trim().Replace("`r`n", "`n")
        } finally {
            [Console]::SetOut($console)
            $writer.Dispose()
        }
    }
    if ($actual -cne $expected) { throw "$id expected [$expected], saw [$actual]" }
    Write-Output "PASS $id [$($actual.Replace("`n", ', '))]"
    $index++
}

$sql = @'
CREATE TABLE stock (id INTEGER PRIMARY KEY, qty INTEGER);
INSERT INTO stock VALUES (16, 5), (17, 7), (18, 4);
SELECT id FROM stock WHERE qty >= 5 ORDER BY id;
SELECT id FROM stock WHERE qty = 5 ORDER BY id;
SELECT id FROM stock WHERE qty > 5 ORDER BY id;
'@
$results = ($sql | sqlite3 -batch -noheader ':memory:') -join ','
if ($LASTEXITCODE -ne 0 -or $results -ne '16,17,16,17') { throw "SQL transfer variants returned [$results]" }
Write-Output 'PASS SQL transfer distinguishes inclusive, equality-only and exclusive filters.'
