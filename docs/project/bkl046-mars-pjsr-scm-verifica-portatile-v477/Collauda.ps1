$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$base='U:\coordinatore-r4-bkl046'
$target=Join-Path $base 'BKL046-MARS-PJSR-SCM-verifica-portatile-v477\Verifica-Sonda-da-Archivio.ps1'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$t=$null
$e=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($target,[ref]$t,[ref]$e)
if($e.Count){ throw 'PJSR_ARCHIVE_FIXTURE_AST' }
foreach($name in 'Read-PinnedZipLeaf','New-ArchiveReadback'){
    $found=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
    if($found.Count -ne 1){throw 'PJSR_ARCHIVE_FIXTURE_FUNCTION'}
    . ([scriptblock]::Create($found[0].Extent.Text))
}
function Expect-Rejection([scriptblock]$Run,[string]$Expected) {
    try { & $Run; throw 'PJSR_ARCHIVE_FIXTURE_WRONG_ACCEPT' }
    catch { if ($_.Exception.Message -cne $Expected) { throw } }
}
$vPath=Join-Path $base 'BKL046-MARS-PJSR-SCM-riscontro-v390.zip'
$mPath=Join-Path $base 'BKL046-MARS-PJSR-commissioning-v375.zip'
$vPin='3ae99592fce7b6b947cba5fa0c888389f2ed40ca0d4b2f40e082cb52d9721949'
$mPin='d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146'
$source=Read-PinnedZipLeaf $vPath 'verifica-sonda.ps1' $vPin 65536
$manifest=Read-PinnedZipLeaf $mPath 'commissioning-manifest.json' $mPin 200000
Expect-Rejection { Read-PinnedZipLeaf $mPath 'commissioning-manifest.json' ('0'*64) 200000 } 'PJSR_ARCHIVE_READBACK_PIN'
Expect-Rejection { Read-PinnedZipLeaf $mPath 'missing.json' $mPin 200000 } 'PJSR_ARCHIVE_READBACK_MEMBER'
Expect-Rejection { Read-PinnedZipLeaf $mPath 'commissioning-manifest.json' $mPin 4 } 'PJSR_ARCHIVE_READBACK_MEMBER'
Expect-Rejection { New-ArchiveReadback ($source.Replace('$source=', '$extra=')) $manifest } 'PJSR_ARCHIVE_READBACK_STRUCTURE'
Expect-Rejection {
    $mutated=New-ArchiveReadback $source ($manifest+' ')
    & $mutated -Mode Fixture
} 'PJSR_VERIFY_MANIFEST_PIN'
$block=[scriptblock]::Create([IO.File]::ReadAllText($target))
$inspected=& $block -Mode Inspect | ConvertFrom-Json
$fixture=& $block -Mode Fixture | ConvertFrom-Json
if ($inspected.manifestFiles -ne 800 -or $inspected.started -cne $false -or
    $fixture.fixtureAccepted -cne $true -or $fixture.serviceStarted -cne $false) { throw 'PJSR_ARCHIVE_FIXTURE_GUARDS' }
[ordered]@{
  inspected=$inspected; originalFixture=$fixture
  archiveRejections=@('badPin','missingMember','sizeBound','structureDrift','alteredManifest')
  elevatedBeforeExecuted=$false; elevatedAfterExecuted=$false; started=$false
}|ConvertTo-Json -Depth 7 -Compress
