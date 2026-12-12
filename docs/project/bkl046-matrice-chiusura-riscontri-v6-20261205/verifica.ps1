param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='db7ec7969d41ba4d43d92481a6117a2a13fac39f'

function Read-Pin([string]$Path,[string]$Local,[string]$Hash) {
    $reply=gh api "repos/$repo/contents/$($Path)?ref=$tip" | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64'){throw "Lettura GitHub fallita per $Path"}
    $remote=[Convert]::FromBase64String($reply.content)
    $localBytes=[IO.File]::ReadAllBytes((Join-Path $root $Local))
    $digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($remote)).ToLowerInvariant()
    if($Hash -cne $digest -or [Convert]::ToBase64String($localBytes) -cne [Convert]::ToBase64String($remote)){
        throw "Copia o impronta differente per $Path"
    }
    [pscustomobject]@{
        Record=[ordered]@{path=$Path;gitBlob=$reply.sha;length=$remote.Length;sha256=$digest}
        Body=([Text.Encoding]::UTF8.GetString($remote)|ConvertFrom-Json -AsHashtable -DateKind String)
    }
}
function Read-Project([string]$Name,[string]$Leaf,[string]$Hash){
    Read-Pin "docs/project/$($Name.ToLowerInvariant())/$Leaf" "$Name\$Leaf" $Hash
}

$previous=Read-Project 'BKL046-matrice-chiusura-riscontri-v5-20261205' 'matrice.json' 'e09920143c41445cc3dfaf69aac0515d58773ad26dc4b7f1c2747ee27358d491'
$base=Read-Project 'BKL046-30Dor-A826-OH-quattro-pose-20261205' 'riscontro-quattro-pose-complete.json' '488a951c269508148acd8e1c7467d30886402d80e58e0003ce7f8a7f95f04cb5'
$sign=Read-Project 'BKL046-30Dor-A826-OH-quattro-pose-20261205' 'riscontro-segno-per-ifu.json' '481c94c65b2ac33d2c0dde5fa18c6a585024ab90d5540abdfe0bc742d515a3e6'
$dark=Read-Project 'BKL046-NGC288-riferimenti-dark-disgiunti-20261205' 'riscontro.json' '7de9e4a2ac470cd8432b3e9b32593fe569489762813e8005e6ae05ed89ead079'
$knowledge=Read-Pin 'docs/bkl046-evidenze-native-20261201/DSG-conoscenza-BKL046-BKL051-v33-20261205/conoscenza.json' 'DSG-conoscenza-BKL046-BKL051-v33-20261205\conoscenza.json' '616f5130965667fa52df249263c2f84ac86d87f315dcca3614ef45bd90d052dd'
if($base.Body.completeScibasicSlots -ne 96 -or $base.Body.rawPoses.Count -ne 4 -or
   @($base.Body.rawPoses | Where-Object ifuCount -ne 24).Count -ne 0 -or
   $base.Body.scipostExecuted -ne $false -or $base.Body.physicalSkyModelVerified -ne $false -or
   $sign.Body.contrastResults.pose4MinusSky.centralPositiveCount -ne 24 -or
   ($sign.Body.negativeInAllPriorPoseComparisons -join ',') -cne '1,8,9' -or
   $dark.Body.disjointReferences.Count -ne 2 -or $dark.Body.physicalAttributionVerified -ne $false -or
   $dark.Body.exposures.Count -ne 16 -or $knowledge.Body.museScibasic.archivedReceiptCount -ne 96 -or
   $knowledge.Body.scientificClosuresClaimed -ne 0){
    throw 'Una condizione dei riscontri è cambiata.'
}
$matrix=$previous.Body
if($matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
    @($matrix.openAxes | Where-Object open -ne $true).Count -or
    @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
    @($matrix.families | Where-Object state -ne 'OPEN').Count -or
    $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
    throw 'Stato della matrice di partenza difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V6'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$additions=@(
    [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($base.Record,$sign.Record)
        measuredDomain='Quattro pose originali MUSE A826, 96 tabelle scibasic, 24 IFU, finestra OH centrale e controlli a ±8 angstrom.'
        supported='La quarta posa mostra contrasto centrale rispetto al cielo positivo in tutti i 24 IFU. Il segno dei contrasti fra pose resta eterogeneo, anche con mediana aggregata stabile togliendo un IFU alla volta.'
        remaining='Convergenza e verifica dei prodotti del cielo, post-elaborazione delle pose, confronto sui cubi e verifica nativa.'}
    [ordered]@{axis='SATURATION_BLEND/1';reviewedEvidence=@($dark.Record)
        measuredDomain='NGC288, 16 matrici di esposizione e chip, due dark WFC con periodi di acquisizione disgiunti da quelli storici.'
        supported='I pixel con disaccordo DQ ricorrente nelle due visite mantengono corrente di buio elevata nei riferimenti esclusi dalla calibrazione delle pose, controllati sullo stesso rivelatore.'
        remaining='Attribuire le singole esclusioni con una misura indipendente e verificare il recupero fotometrico a supporto controllato nella routine PixInsight nativa.'}
)
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$additions
foreach($byAxis in $additions){
    if(@($matrix.openAxes | Where-Object id -eq $byAxis.axis).Count -ne 1){throw "Asse sconosciuto $($byAxis.axis)"}
    $name=$byAxis.axis.Split('/')[0]
    $family=@($matrix.families | Where-Object family -eq $name)
    if($family.Count -ne 1){throw "Famiglia non riconciliata $name"}
    $family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$byAxis.reviewedEvidence
}
$data=$matrix | ConvertTo-Json -Depth 20
$fp=[IO.File]::Open($Report,'CreateNew','Write','None')
try {$bytes=[Text.UTF8Encoding]::new($false).GetBytes($data+[char]10);$fp.Write($bytes,0,$bytes.Length)} finally {$fp.Dispose()}
