param([Parameter(Mandatory=$true)][string]$Report)

$ErrorActionPreference='Stop'
$h='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$before='7626ed22c5dba6cef7e0fb35e5834c9e2e8de87f'
$after='08922dd071491cf2651b551d74fbc952af7896e7'
$archiveAlias=@{'bkl046-ngc1850-copertura-spettrale-617-20261204'='BKL046-NGC1850-spettro-risorsa-CDS-v2-20261204'}
$allowedVariants=@(
    'docs/project/bkl046-ngc1850-copertura-spettrale-617-20261204/README.md'
    'docs/project/bkl046-ngc1850-wifes-ingressi-20261204/README.md'
)
function Get-GitBlob([byte[]]$Bytes) {
    $header=[Text.Encoding]::ASCII.GetBytes("blob $($Bytes.Length)"+[char]0)
    [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($header+$Bytes))).ToLowerInvariant()
}
function Get-Sha256([byte[]]$Bytes) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant()
}
function Read-RemoteCopy([string]$RelativePath,[string]$Commit,[string]$Blob) {
    $reply=gh api "repos/$repo/contents/$($RelativePath)?ref=$Commit" | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64' -or ($Blob -and $reply.sha -cne $Blob)){
        throw "Risposta GitHub non valida per $RelativePath"
    }
    $bytes=[Convert]::FromBase64String($reply.content)
    if((Get-GitBlob $bytes) -cne $reply.sha){throw "Copia GitHub difforme per $RelativePath"}
    $target=Join-Path (Join-Path (Join-Path $PSScriptRoot 'copia-da-github') $Commit) $RelativePath
    if(Test-Path -LiteralPath $target -PathType Leaf){
        if((Get-GitBlob ([IO.File]::ReadAllBytes($target))) -cne $reply.sha) { throw "Copia archiviata difforme per $RelativePath" }
    } else {
        $null=New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target)
        $stream=[IO.File]::Open($target,'CreateNew','Write','None')
        try { $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
    }
    [ordered]@{gitBlob=$reply.sha;sha256=(Get-Sha256 $bytes);bytes=$bytes.Length}
}

$remote=gh api "repos/$repo/compare/$before...$after" | ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or $remote.status -cne 'ahead' -or $remote.ahead_by -ne 18 -or
   $remote.base_commit.sha -cne $before -or $remote.commits[-1].sha -cne $after -or $remote.files.Count -ne 71){
    throw 'Intervallo remoto difforme.'
}
$objects=@(
    foreach($entry in $remote.files | Sort-Object filename){
        $isAllowedVariant=$entry.filename -cin $allowedVariants
        if($entry.status -cne 'added' -and ($entry.status -cne 'modified' -or -not $isAllowedVariant)){
            throw "Modifica fuori perimetro per $($entry.filename)"
        }
        $parts=$entry.filename.Split('/')
        $folder=$parts[-2]
        $volume=if($folder -like 'bkl051-*'){'K'}else{'H'}
        $archive=if($volume -eq 'K'){$k}else{$h}
        if($archiveAlias.ContainsKey($folder)){ $folder=$archiveAlias[$folder] }
        $local=Join-Path (Join-Path $archive $folder) $parts[-1]
        $bytes=[IO.File]::ReadAllBytes($local)
        $blob=Get-GitBlob $bytes
        $localDigest=Get-Sha256 $bytes
        $item=[ordered]@{github=$entry.filename; change=$entry.status; archive=$volume; localSha256=$localDigest}
        if($blob -ceq $entry.sha){
            $item['origin']='original_archive'
            $item['gitBlob']=$blob
            $item['sha256']=$localDigest
            $item['bytes']=$bytes.Length
        } else {
            if(-not $isAllowedVariant){throw "Riscontro locale difforme per $($entry.filename)"}
            $item['origin']='github_editorial_copy'
            $verified=Read-RemoteCopy $entry.filename $after $entry.sha
            foreach($key in $verified.Keys){$item[$key]=$verified[$key]}
            if($entry.status -ceq 'modified'){
                $item['previousPublicRevision']=Read-RemoteCopy $entry.filename $before
            }
        }
        $item
    }
)
if(@($objects | Where-Object origin -eq 'original_archive').Count -ne 69){
    throw 'Corrispondenza archivio e GitHub difforme.'
}
$preflight=Get-Content -LiteralPath (Join-Path $k 'BKL051-F06-preflight-installato-DSG-Shared-20261204\riscontro.json') -Raw | ConvertFrom-Json
if($preflight.productionPreflightPassed -or $preflight.archivedMembersMatchingStage -ne 158 -or
   @($preflight.processInventoryChecks | Where-Object { !$_.session0Visible -or $_.pixInsightInstances -ne 1 }).Count){
    throw 'Rapporto F06 difforme.'
}
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=Get-Content -LiteralPath (Join-Path $state 'active.json') -Raw | ConvertFrom-Json
$activePin=(Get-FileHash -LiteralPath (Join-Path $state 'active.json')).Hash.ToLowerInvariant()
$released=Test-Path -LiteralPath (Join-Path $state 'fe07f35f-ab77-430a-87b7-a529f2187768-released.json')
$service=Get-Service -Name 'DSGMarsPjsrIssuer'
$pi=@(Get-Process PixInsight -ErrorAction SilentlyContinue)
if($activePin -cne 'dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9' -or
   $active.reservation -cne 'fe07f35f-ab77-430a-87b7-a529f2187768' -or $released -or
   $service.Status -ne 'Stopped' -or $pi.Count -ne 1 -or $pi[0].Id -ne 12004 -or $pi[0].SessionId -ne 2){
    throw 'Lo stato R4 o PixInsight è cambiato durante la riconciliazione.'
}
$result=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V18'
    previousKnowledgeCommit=$before
    evidenceEndCommit=$after
    reconciledCommits=$remote.commits.sha
    verifiedObjects=$objects
    operationalSnapshot=[ordered]@{
        bkl051StageFilesVerifiedInArchivedPreflight=$preflight.archivedMembersMatchingStage
        bkl051PreflightPassed=$preflight.productionPreflightPassed
        bkl051Outstanding=$preflight.prerequisitesOutstanding
        retainedReservation=$active.reservation
        retainedReservationSha256=$activePin
        releaseRecordPresent=$released
        marsIssuerStatus=[string]$service.Status
        existingPixInsightProcess=[ordered]@{pid=$pi[0].Id; session=$pi[0].SessionId}
    }
    nativeExecutionsByThisAudit=0
    scientificClosuresClaimed=0
}
$b=[Text.Encoding]::UTF8.GetBytes(($result | ConvertTo-Json -Depth 14)+[Environment]::NewLine)
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try { $f.Write($b,0,$b.Length) } finally { $f.Dispose() }
"File verified: $($objects.Count)"
