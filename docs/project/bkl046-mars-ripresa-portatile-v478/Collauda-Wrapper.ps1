$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478'
$p=Join-Path $base 'Riprendi-Sonda-Portatile.ps1'
$t=$null
$e=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e)
if($e.Count){ throw 'AST' }
$check=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Require-Inspection'},$true))
. ([scriptblock]::Create($check[0].Extent.Text))
$row=[ordered]@{schema='BKL046_MARS_PROBE_RESUME_INSPECT_V1';bootId=23;dispatch=$false;terminal=$false;
   intentSha256='df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda'}
Require-Inspection ([pscustomobject]$row)
foreach($key in @($row.Keys)){
    $value=$row[$key]
    $row[$key]=$null
    try {
        try{ Require-Inspection ([pscustomobject]$row); throw 'WRONG_ACCEPT' }
        catch{if($_.Exception.Message -cne 'PJSR_PORTABLE_INSPECT_RESULT'){throw}}
    } finally { $row[$key]=$value }
}
$script=[scriptblock]::Create([IO.File]::ReadAllText($p))
try{ & $script -Mode Inspect; throw 'WRONG_ACCEPT' }
catch{if($_.Exception.Message -cne 'MARS_INPUT_PRODUCTION_ADMIN'){throw}}
[ordered]@{psVersion=$PSVersionTable.PSVersion.ToString();inspectionFieldsValidated=5;ordinaryTokenRejected=$true;started=$false}|ConvertTo-Json -Compress
