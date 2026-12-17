param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='0ccddc68c5afaae8d06a915f9d0bf70aa889b175'
$fixture='BKL051-F06-loader-sigillato-M51-20261204'
$fixturePin='a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a'
$subjectPin='3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3'
$arbPin='cd1c2d40c63acec62af1a87280024ccdb6eb731efc78b34b85b0c171f0b3fe99'
$rqPin='26747e9ada9ad880236de2e4834f00d7b383f0c298d2e34266b4453658980f20'

function Hash([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Evidence([string]$LocalDir,[string]$PublicDir,[string]$Pin) {
    $relative="$PublicDir/riscontro.json"
    $local=Join-Path (Join-Path $k $LocalDir) 'riscontro.json'
    $remote=gh api "repos/$repo/contents/$($relative)?ref=$tip"
    if($LASTEXITCODE -ne 0){throw "Lettura GitHub interrotta: $relative"}
    $blob=$remote|ConvertFrom-Json
    $bytes=[Convert]::FromBase64String($blob.content)
    if((Hash $local) -cne $Pin -or [Convert]::ToBase64String([IO.File]::ReadAllBytes($local)) -cne [Convert]::ToBase64String($bytes)){
        throw "Riscontro locale o remoto difforme: $relative"
    }
    [pscustomobject]@{
        reference=[ordered]@{path=$relative;gitBlob=$blob.sha;sha256=$Pin;bytes=$bytes.Length}
        body=([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json -AsHashtable)
    }
}

$folder=Join-Path $k $fixture
$archive=Join-Path $folder 'F06-M51-ingresso-operativo-candidata.zip'
$arbFile=Join-Path $folder 'ARB-tecnica-ingresso.json'
$rqFile=Join-Path $folder 'RQ-tecnica-ingresso.json'
if((Hash $archive) -cne $fixturePin -or (Hash $arbFile) -cne $arbPin -or (Hash $rqFile) -cne $rqPin){
    throw 'Dossier tecnico modificato.'
}
$zip=[IO.Compression.ZipFile]::OpenRead($archive)
try {
    $matches=@($zip.Entries|Where-Object FullName -ceq 'review-subject.json')
    if($matches.Count -ne 1){throw 'Soggetto di revisione assente o duplicato.'}
    $f=$matches[0].Open()
    try { $actual=(Get-FileHash -InputStream $f -Algorithm SHA256).Hash.ToLowerInvariant() }
    finally {$f.Dispose()}
    if($actual -cne $subjectPin){throw 'Soggetto di revisione difforme.'}
}
finally {$zip.Dispose()}
$arb=Get-Content -LiteralPath $arbFile -Raw|ConvertFrom-Json -AsHashtable
$rq=Get-Content -LiteralPath $rqFile -Raw|ConvertFrom-Json -AsHashtable
if($arb.role -cne 'ARB' -or $rq.role -cne 'RQ' -or $arb.reviewer -eq $rq.reviewer -or
   $rq.basedOnArbSha256 -cne $arbPin -or $arb.closedFindings.Count -ne 2){
    throw 'Catena di revisione differente.'
}
foreach($receipt in $arb,$rq){
    if($receipt.decision -cne 'APPROVED_TECHNICAL_FIXTURE_ONLY' -or
       $receipt.candidateArchiveSha256 -cne $fixturePin -or $receipt.subjectSha256 -cne $subjectPin -or
       $receipt.scope.offlineOnly -ne $true -or $receipt.scope.productionTrustAttested -ne $false -or
       $receipt.scope.productionSignatureIssued -ne $false -or $receipt.scope.canonicalAdmission -ne $false){
        throw 'I riscontri della candidata non hanno il perimetro di laboratorio atteso.'
    }
    foreach($name in 'avvia-ingresso.cjs','ingresso.cjs'){
        if((Hash (Join-Path $folder $name)) -cne $receipt.outerWrapperSha256[$name]){
            throw "Wrapper difforme: $name"
        }
    }
}

$prefix='docs/bkl046-evidenze-native-20261201'
$local='BKL051-F06-confondimento-ordine-pausa-20261204'
$design=Evidence $local "$prefix/$local" 'e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333'
$local='BKL051-F06-telemetria-protocollo-20261204'
$telemetry=Evidence $local "$prefix/$local" '3c7a6c74b765c0b478d303316d949def8d03eec8ba7a048e2a1adb0c6343e22e'
$local='BKL051-F06-telemetria-header-XISF-20261204'
$headers=Evidence $local "$prefix/$local" 'd9129257ec16a6090dbede66a5e81fdf35d50accc6b752e288946e619cc4bd32'
$local='BKL051-F06-profilo-primo-frame-controllato-20261204'
$first=Evidence $local "$prefix/$local" 'a2d0cf09a7fb7f96ec332af3f72bd8dc4b9a3c645158c3ec11c750574bbd22a4'
$monitor=Evidence 'BKL051-F06-illuminazione-inviluppo-20261204' 'docs/project/bkl051-f06-illuminazione-inviluppo-20261204' 'db35be0505b65f875dc24a76acf20567fa0367125b51a3ca410dd0f8c4b7a5e5'
$spatial=Evidence 'BKL051-F06-guadagno-ingresso-regionale-20261204' 'docs/project/bkl051-f06-guadagno-ingresso-regionale-20261204' 'f8d292631b5dc27d0358c465faf8b46cf44e7df8a50f56f9666a8da00f6c4739'
if($telemetry.body.fixtureBlocks -ne 40 -or $telemetry.body.fixtureFrameByteStreams -ne 240 -or
   $headers.body.checkedHeaders -ne 240 -or $headers.body.externalCameraAttestationVerified -ne $false -or
   $first.body.syntheticOnlyForNewDesign -ne $true -or
   $monitor.body.physicalMonitorQualification -ne $false -or $spatial.body.integration.files.Count -ne 24 -or
   $spatial.body.integration.spatialCounts.WITHIN_FOR_ALL_RATIOS -ne 54 -or
   $spatial.body.integration.nativeAdmissionRequested -ne $false){
    throw 'Classificazione dei banchi scientifici inattesa.'
}
$data=[ordered]@{
    schema='BKL051_F06_OPEN_QUALIFICATION_CHAIN_V1';githubReadBackCommit=$tip
    loader=[ordered]@{archiveSha256=$fixturePin;subjectSha256=$subjectPin;
        arbTechnicalReceiptSha256=$arbPin;rqTechnicalReceiptSha256=$rqPin;
        reviewedFindings=$arb.closedFindings;scope='APPROVED_TECHNICAL_FIXTURE_ONLY'}
    firstFrame=[ordered]@{checkedEvidence=@($design.reference,$telemetry.reference,$headers.reference,$first.reference);
        missing=@('Attestazione camera 695A-M e seriale', 'Originali del disegno a due sessioni', 'Log acquisizione autenticati e legame temporale con XISF')}
    photonTransfer=[ordered]@{checkedEvidence=@($monitor.reference,$spatial.reference);
        missing=@('Originali flat e dark appaiati', 'Registri monitor e attestazioni di calibrazione e sincronizzazione', 'Soglie e incertezza empirica fissate nel piano')}
    operational=[ordered]@{missing=@('Fiducia di produzione e soggetto definitivo con ricevute ARB/RQ', 'Qualifica Qt sul soggetto corrente', 'Riconciliazione BKL-046 e ammissione canonica R4');
        signedProductionSubjectVerified=$false;physicalInputsVerified=$false;nativeAdmissionRequested=$false}
}
$json=$data|ConvertTo-Json -Depth 10
$fp=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {$bytes=[Text.UTF8Encoding]::new($false).GetBytes($json+[char]10);$fp.Write($bytes,0,$bytes.Length)}
finally {$fp.Dispose()}
