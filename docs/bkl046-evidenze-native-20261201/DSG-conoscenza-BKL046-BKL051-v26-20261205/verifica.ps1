param([Parameter(Mandatory=$true)][string]$Report)

$ErrorActionPreference='Stop'
$h='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$before='719067d6218b37f0ac062fcefcf8762ae63c7418'
$after='01f4cab6fde993c30eb11dfb84101a5e6e0e4905'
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
    $camera=@(Get-PnpDevice -PresentOnly | Where-Object InstanceId -Match '^USB\\VID_1618&PID_695[23](?:[\\&]|$)')
    if($camera.Count -ne 0){throw 'Disponibilita USB QHY695A cambiata.'}
    $transition='C:\Program Files\DSG-MARS-PJSR-Transition'
    $reservation=$active.reservation
    foreach($name in "MARS-v12-entry-$reservation.json","MARS-v12-authority-$reservation","MARS-v12-journal-$reservation"){
        try {
            $null=Get-Item -LiteralPath (Join-Path $transition $name) -ErrorAction Stop
            throw "Oggetto R4 comparso: $name"
        } catch {
            if($_.CategoryInfo.Category -ne 'ObjectNotFound'){throw}
        }
    }
    [ordered]@{
        retainedReservation=$active.reservation
        reservationSha256=(Get-Sha256 $value)
        releaseRecordPresent=$false
        transitionAnchorPresent=$false
        transitionAuthorityFolderPresent=$false
        transitionJournalPresent=$false
        qhy695aHardwareMatches=$camera.Count
        marsIssuerStatus=[string]$service.Status
        existingPixInsight=[ordered]@{pid=$pi[0].Id; session=$pi[0].SessionId}
    }
}

$previousDigest='6922b11c0927a2f04782010f3a01d4e11d683c3324ee33e3ab820df882f43183'
$previousRelative='DSG-conoscenza-BKL046-BKL051-v25-20261205/conoscenza.json'
$previous=[IO.File]::ReadAllBytes((Join-Path $h $previousRelative))
$remote=gh api "repos/$repo/contents/docs/bkl046-evidenze-native-20261201/$($previousRelative)?ref=$before" --jq '.content'
if($LASTEXITCODE -ne 0 -or (Get-Sha256 $previous) -cne $previousDigest -or
   (Get-Sha256 ([Convert]::FromBase64String((($remote -join '') -replace '\s','')))) -cne $previousDigest){
    throw 'Indice precedente difforme.'
}
$start=Read-R4
$delta=gh api "repos/$repo/compare/$before...$after" | ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or $delta.status -cne 'ahead' -or $delta.base_commit.sha -cne $before -or
   $delta.commits[-1].sha -cne $after -or $delta.total_commits -ne 11 -or $delta.commits.Count -ne 11 -or $delta.files.Count -ne 37 -or
   @($delta.files | Where-Object { $_.status -notin "added","modified" }).Count -ne 0){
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
        $mapped=$relative
        $local=Join-Path $archive $mapped
        $bytes=[IO.File]::ReadAllBytes($local)
        $blob=Get-GitBlob $bytes
        if($blob -cne $item.sha){
            throw "Archivio difforme per $($item.filename)"
        }
        [ordered]@{github=$item.filename;archive=$volume;filename=$mapped;gitBlob=$blob
                   sha256=(Get-Sha256 $bytes);bytes=$bytes.Length
                   archiveOrigin="LOCAL_PROJECT_SOURCE"; status=$item.status}
    }
)

$poseRoot=Join-Path $h 'BKL046-30Dor-A826-scibasic-quattro-pose-20261205\base-scientifica'
$poseCounts=[ordered]@{'01'=24;'02'=24;'03'=8}
$poseReceipts=@(
    foreach($pose in $poseCounts.Keys) {
        for($index=1;$index -le $poseCounts[$pose];$index++) {
            $ifu='{0:D2}' -f $index
            $receiptFile=Join-Path $poseRoot "posa-$pose\IFU-$ifu\riscontro.json"
            $bytes=[IO.File]::ReadAllBytes($receiptFile)
            $receipt=[Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
            if($receipt.rows -le 0 -or $receipt.finiteNonnegativeRows -le 0 -or
                $receipt.tarSha256 -cnotmatch '^[a-f0-9]{64}$' -or
                @($receipt.products.PSObject.Properties).Count -ne 2){
                throw "Ricevuta IFU non valida: $pose/$ifu"
            }
            $names=@("PIXTABLE_OBJECT_0001-$ifu.fits","OBJECT_RED_0001-$ifu.fits")
            foreach($name in $names){
                if($receipt.products.$name -cnotmatch '^[a-f0-9]{64}$' -or
                    -not (Test-Path -LiteralPath (Join-Path (Split-Path -Parent $receiptFile) $name) -PathType Leaf)){
                    throw "Prodotto IFU non riscontrato: $pose/$ifu/$name"
                }
            }
            [ordered]@{pose=$pose;ifu=$ifu;receiptSha256=(Get-Sha256 $bytes);transferredSha256=$receipt.tarSha256}
        }
    }
)

$matrixFile=Join-Path $h 'BKL046-matrice-chiusura-riscontri-v3-20261204\matrice.json'
$matrixBytes=[IO.File]::ReadAllBytes($matrixFile)
$matrixDigest=Get-Sha256 $matrixBytes
if ($matrixDigest -cne '8c63ac7b11c606fdd06fe752d4e5de69f4acfa99b1261c22b0e0f278afac7d78') {
    throw 'La matrice di chiusura è cambiata.'
}
$matrix=[Text.Encoding]::UTF8.GetString($matrixBytes) | ConvertFrom-Json
$end=Read-R4
if(($start|ConvertTo-Json -Compress) -cne ($end|ConvertTo-Json -Compress)){
    throw 'Lo stato R4 è cambiato nel corso della verifica.'
}
$outcome=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V26'
    previousKnowledgeCommit=$before
    previousKnowledgeSha256=$previousDigest
    evidenceEndCommit=$after
    reconciledCommits=$delta.commits.sha
    verifiedObjects=$records
    baselineMatrixSchema=$matrix.schema
    baselineMatrixSha256=$matrixDigest
    baselineMatrixCounts=$matrix.counts
    operationalSnapshot=$end
    museScibasic=[ordered]@{expectedSlots=96;archivedReceiptCount=$poseReceipts.Count;receipts=$poseReceipts;evidence="FITS verifier receipts and product presence";skyModelConvergenceProven=$false}
    pixInsightExecutionsByAudit=0
    scientificClosuresClaimed=0
}
$b=[Text.Encoding]::UTF8.GetBytes(($outcome|ConvertTo-Json -Depth 14)+[char]10)
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$f.Write($b,0,$b.Length)}finally{$f.Dispose()}
$records | Group-Object { $_["archive"] } | Select-Object Name,Count
