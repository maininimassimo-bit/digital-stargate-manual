param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='ba6aec05b532d6d48e1e6383d047818d7572fa9e'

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

$previous=Read-Project 'BKL046-matrice-chiusura-riscontri-v4-20261205' 'matrice.json' 'fcb2dd8533ed348768a806460dc0bfd4e6518f9a880ca3e3f0728b7b63f3c84c'
$oh=Read-Project 'BKL046-30Dor-A826-OH-sensibilita-supporto-20261205' 'riscontro.json' '42265cb258dc7fc57c85ead9e8401acde6353297d818a6c0267f35fca67eb395'
$four=Read-Project 'BKL046-30Dor-A826-OH-quattro-pose-20261205' 'rollup-08-a.json' 'f472ce974184b8f952c4f60c82890fb11fdbe88dda0d31ebfcd2682818b7b2a7'
$recurrence=Read-Project 'BKL046-NGC288-ripetizione-DQ4096-per-pixel-20261205' 'sensibilita.json' 'b065f84b07460b24f38956e787b5ca048b5e12631e43a9919a551a29d999f044'
$knowledge=Read-Pin 'docs/bkl046-evidenze-native-20261201/DSG-conoscenza-BKL046-BKL051-v31-20261205/conoscenza.json' 'DSG-conoscenza-BKL046-BKL051-v31-20261205\conoscenza.json' 'a0ffb657f490d848b6061360e073a78c9ea5ceb2bd29758735162f4375f4100e'

if($oh.Body.physicalSkyModelVerified -ne $false -or $oh.Body.results['0'].excludedSlices -ne 17 -or
   $four.Body.completeIfuCoverage -ne $false -or $four.Body.ifus.Count -ne 8 -or
   $recurrence.Body.physicalAttributionVerified -ne $false -or $recurrence.Body.exposures.Count -ne 16 -or
   $recurrence.Body.detectors['1'].fltOnly.crossVisitSharedCoordinates -ne 450 -or
   $recurrence.Body.detectors['2'].replayOnly.crossVisitSharedCoordinates -ne 961 -or
   $knowledge.Body.museScibasic.archivedReceiptCount -ne 84 -or $knowledge.Body.scientificClosuresClaimed -ne 0){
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
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V5'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$additions=@(
    [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($oh.Record,$four.Record)
        measuredDomain='Confronto OH 6568,780 Å su coordinate del rivelatore, tre pose complete e prefisso di otto IFU della quarta.'
        supported='La terza posa esclude 17 slice centrali. La scomposizione misura separatamente la selezione delle slice e il cambiamento dei pixel corrispondenti. Il prefisso a quattro pose conserva 380 slice su 381.'
        remaining='Convergenza del modello del cielo, copertura di tutta la quarta posa, post-elaborazione e confronto indipendente sul cubo e in PixInsight.'}
    [ordered]@{axis='SATURATION_BLEND/1';reviewedEvidence=@($recurrence.Record)
        measuredDomain='Otto pose ACS/WFC F606W di NGC288, due visite e due chip, confronto FLT e replay AstroDrizzle su FLC.'
        supported='I disaccordi sono più ricorrenti alla stessa coordinata che nelle 16 traslazioni provate. Il rapporto osservato su atteso persiste con quattro dimensioni del tassello.'
        remaining='Attribuire le cause con verifiche fisiche, misurare il recupero fotometrico su campi indipendenti e confrontare il comportamento nativo.'}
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
