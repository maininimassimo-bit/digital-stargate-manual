param([Parameter(Mandatory=$true)][string]$Report)

$ErrorActionPreference='Stop'
$h='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$before='fc839e3468ce5499305bcc121535242ed91ae69a'
$after='d64cecfa8d3ef0ed070f454966e396ca5f951e9f'
$aliases=@{
    'bkl046-30dor-a826-lsf-cielo-storico-20261204'='BKL046-30Dor-A826-master-integrali-20261204'
    'bkl046-30dor-a826-lsf-parametri-20261204'='BKL046-30Dor-A826-master-integrali-20261204'
}
$overrides=@{
    'bkl046-30dor-a826-lsf-cielo-storico-20261204/README.md'='BKL046-30Dor-A826-master-integrali-20261204/README-LSF.md'
    'bkl046-30dor-a826-lsf-parametri-20261204/README.md'='BKL046-30Dor-A826-master-integrali-20261204/README-parametri-LSF.md'
    'bkl046-30dor-a826-master-integrali-20261204/README.md'='BKL046-30Dor-A826-master-integrali-20261204/README-master.md'
    'bkl051-f06-identificabilita-ordine-acquisizione-20261204/riscontro.json'='BKL051-F06-identificabilita-ordine-acquisizione-20261204/riscontro-definitivo.json'
    'bkl051-f06-variante-ordine-telemetria-20261204/riscontro.json'='BKL051-F06-variante-ordine-telemetria-20261204/riscontro-definitivo.json'
}

function Get-Sha256([byte[]]$Bytes) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant()
}

function Get-GitBlob([byte[]]$Bytes) {
    $prefix=[Text.Encoding]::ASCII.GetBytes("blob $($Bytes.Length)"+[char]0)
    [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($prefix+$Bytes))).ToLowerInvariant()
}

function Read-R4 {
    $state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
    $activeFile=Join-Path $state 'active.json'
    $value=[IO.File]::ReadAllBytes($activeFile)
    $active=[Text.Encoding]::UTF8.GetString($value)|ConvertFrom-Json
    $pi=@(Get-Process PixInsight -ErrorAction SilentlyContinue)
    $service=Get-Service -Name 'DSGMarsPjsrIssuer'
    if($active.reservation -cne 'fe07f35f-ab77-430a-87b7-a529f2187768' -or
       (Get-Sha256 $value) -cne 'dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9' -or
       (Test-Path -LiteralPath (Join-Path $state "$($active.reservation)-released.json")) -or
       $service.Status -ne 'Stopped' -or $pi.Count -ne 1 -or $pi[0].Id -ne 12004 -or $pi[0].SessionId -ne 2){
        throw 'Stato R4 diverso dal riscontro da consolidare.'
    }
    [ordered]@{
        retainedReservation=$active.reservation
        reservationSha256=(Get-Sha256 $value)
        releaseRecordPresent=$false
        marsIssuerStatus=[string]$service.Status
        existingPixInsight=[ordered]@{pid=$pi[0].Id; session=$pi[0].SessionId}
    }
}

$start=Read-R4
$delta=gh api "repos/$repo/compare/$before...$after" | ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or $delta.status -cne 'ahead' -or $delta.base_commit.sha -cne $before -or
   $delta.commits[-1].sha -cne $after -or $delta.total_commits -ne 28 -or $delta.commits.Count -ne 28 -or
   $delta.files.Count -ne 121 -or @($delta.files | Where-Object status -cne 'added').Count){
    throw 'Intervallo remoto difforme.'
}

$records=@(
    foreach($item in $delta.files | Sort-Object filename){
        $relative=$item.filename -creplace '^docs/project/',''
        if($relative -ceq $item.filename -or $relative -notmatch '^bkl0(46|51)-[-a-z0-9]+/'){
            throw "Percorso fuori perimetro $($item.filename)"
        }
        $upper,$leaf=$relative -split '/',2
        $volume=if($upper -like 'bkl051-*'){'K'}else{'H'}
        $archive=if($volume -eq 'K'){$k}else{$h}
        if($overrides.ContainsKey($relative)){
            $mapped=$overrides[$relative]
        } elseif($aliases.ContainsKey($upper)){
            $mapped="$($aliases[$upper])/$leaf"
        } else {
            $mapped=$relative
        }
        $local=Join-Path $archive $mapped
        $bytes=[IO.File]::ReadAllBytes($local)
        $blob=Get-GitBlob $bytes
        if($blob -cne $item.sha){
            throw "Archivio difforme per $($item.filename)"
        }
        [ordered]@{github=$item.filename;archive=$volume;filename=$mapped;gitBlob=$blob
                   sha256=(Get-Sha256 $bytes);bytes=$bytes.Length}
    }
)

$matrix=Get-Content -Raw -LiteralPath (Join-Path $h 'BKL046-matrice-chiusura-riscontri-v3-20261204\matrice.json') | ConvertFrom-Json
$preflight=Get-Content -Raw -LiteralPath (Join-Path $k 'BKL051-F06-preflight-installato-DSG-Shared-20261204\riscontro.json') | ConvertFrom-Json
$reconnect=Get-Content -Raw -LiteralPath (Join-Path $k 'BKL051-F06-riconnessione-ingresso-laboratorio-20261204\riscontro.json') | ConvertFrom-Json
if($preflight.productionPreflightPassed -or $preflight.archivedMembersMatchingStage -ne 158 -or
   $reconnect.headerCount -ne 336 -or $reconnect.byteStreamCount -ne 336 -or $reconnect.realCameraAcquired){
    throw 'Stato documentale BKL-051 difforme.'
}
$end=Read-R4
if(($start|ConvertTo-Json -Compress) -cne ($end|ConvertTo-Json -Compress)){
    throw 'Lo stato R4 è cambiato nel corso della verifica.'
}
$outcome=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V19'
    previousKnowledgeCommit=$before
    evidenceEndCommit=$after
    reconciledCommits=$delta.commits.sha
    verifiedObjects=$records
    baselineMatrixSchema=$matrix.schema
    operationalSnapshot=$end
    bkl051InstalledPreflightFiles=$preflight.archivedMembersMatchingStage
    bkl051LabHeaderChecks=$reconnect.headerCount
    bkl051ProductionPreflightPassed=$preflight.productionPreflightPassed
    bkl051ControlledCameraAcquisitionVerified=$reconnect.realCameraAcquired
    nativeExecutionsByAudit=0
    scientificClosuresClaimed=0
}
$b=[Text.Encoding]::UTF8.GetBytes(($outcome|ConvertTo-Json -Depth 14)+[char]10)
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$f.Write($b,0,$b.Length)}finally{$f.Dispose()}
"Archivi verificati: $($records.Count)"
