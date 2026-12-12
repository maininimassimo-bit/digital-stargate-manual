param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='406706fa34764f3f4e49d441aa434da5bf408a8d'

function Read-Pin([string]$RemotePath,[string]$LocalPath,[string]$Pin) {
    $reply=gh api "repos/$repo/contents/$($RemotePath)?ref=$tip"
    if($LASTEXITCODE -ne 0){throw "Lettura GitHub fallita: $RemotePath"}
    $item=$reply|ConvertFrom-Json
    $raw=[Convert]::FromBase64String($item.content)
    $hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw)).ToLowerInvariant()
    $local=[IO.File]::ReadAllBytes((Join-Path $root $LocalPath))
    if($hash -cne $Pin -or [Convert]::ToBase64String($local) -cne [Convert]::ToBase64String($raw)){
        throw "Copia o impronta differente: $RemotePath"
    }
    [pscustomobject]@{
        Record=[ordered]@{path=$RemotePath;gitBlob=$item.sha;length=$raw.Length;sha256=$hash}
        Body=([Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json -AsHashtable)
    }
}

$previous=Read-Pin 'docs/project/bkl046-matrice-chiusura-riscontri-20261204/matrice.json' 'BKL046-matrice-chiusura-riscontri-20261204\matrice.json' '27f2229bc3afe86fec161de75b5346f417f79ef7058ca03070486ad10ffc2f41'
$detector=Read-Pin 'docs/project/bkl046-ngc288-calacs-dq-intero-rivelatore-20261204/riscontro.json' 'BKL046-NGC288-CALACS-DQ-intero-rivelatore-20261204\riscontro.json' '2755fb95facf375526a5e8b820a7053d4edc9dd5d7da302841bf1c888fcda0f0'
$paired=Read-Pin 'docs/project/bkl046-ngc288-rigioco-maschere-fotometria-20261204/riscontro.json' 'BKL046-NGC288-rigioco-maschere-fotometria-20261204\riscontro.json' '43bd1fc6fc8abc49d12163bb4d2525bdb6dda463058ec3d7ad00ad7c067b1d74'
$zones=Read-Pin 'docs/project/bkl046-ngc288-dq4096-per-zona-20261204/riscontro.json' 'BKL046-NGC288-DQ4096-per-zona-20261204\riscontro.json' 'd2641522c92959e0fe9366211bd9c91a89361e293486f2abb4d95ecca5ee6af8'
$muse=Read-Pin 'docs/project/bkl046-ngc1850-muse-scomposizione-bande-20261204/riscontro.json' 'BKL046-NGC1850-MUSE-scomposizione-bande-20261204\riscontro.json' 'c60a56cad256655bc33027e55b165975bcbaf4cf2db40ba11243c084bf54ebda'
if($detector.Body.totals.pixels -ne 134217728 -or $detector.Body.totals.dq4096Removed -ne 624963 -or
   $detector.Body.totals.sciBitPatternChanged -ne 0 -or $detector.Body.totals.errBitPatternChanged -ne 0 -or
   $detector.Body.totals.otherDQChanged -ne 0 -or $paired.Body.detectorComparisonSha256 -cne $detector.Record.sha256 -or
   $zones.Body.pairSha256 -cne $paired.Record.sha256 -or $paired.Body.records.Count -ne 64 -or
   $paired.Body.scores.replay.withinTolerance -ne 41 -or
   $zones.Body.variants[1].recovered -ne 8 -or $zones.Body.variants[2].recovered -ne 2 -or
   $zones.Body.variants[4].recovered -ne 0 -or $zones.Body.variants[7].recovered -ne 10){
    throw 'La catena dei riscontri NGC 288 non coincide.'
}
foreach($entry in $detector,$paired,$zones){
    if($entry.Body.scientificClosures -ne 0 -or $entry.Body.nativePixInsightRuns -ne 0){throw 'Classificazione del riscontro inattesa.'}
}
$matrix=$previous.Body
if($matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes|Where-Object {$_.open -ne $true}).Count -or
   @($matrix.openOwnerCriteria|Where-Object {$_.status -ne 'NOT_YET_SATISFIED'}).Count -or
   @($matrix.families|Where-Object {$_.state -ne 'OPEN'}).Count -or $matrix.scientificClosures -ne 0){
    throw 'La matrice di partenza non ha lo stato atteso.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261204_V2'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.evidenceByAxis=@(
    [ordered]@{axis='SATURATION_BLEND/1'; reviewedEvidence=@($detector.Record,$paired.Record,$zones.Record)
        measuredDomain='NGC 288, ACS/WFC F606W, otto pose lunghe su due visite e due pose brevi di riferimento.'
        supported='Bit 4096 isolato su tutto il rivelatore. La maschera FLT e quella dal replay FLC mantengono le stesse 41 decisioni valide su 64. Otto recuperi dal nucleo e due dalla restante apertura.'
        remaining='Attribuire i flag con verifiche fisiche indipendenti, misurare la relativa incertezza del recupero vicino al limite su campi disgiunti e verificare la routine nativa nel dominio congelato.'}
    [ordered]@{axis='FILTER_COLOR/4'; reviewedEvidence=@($muse.Record)
        measuredDomain='NGC 1850, scomposizione delle bande su visite MUSE e filtri HST per il campione documentato.'
        supported='La sensibilità del rapporto fra bande è risolta per visita e per modello nei prodotti confrontati.'
        remaining='Ottenere lo spettro specifico 617 o il riferimento equivalente, separare le sistematiche delle visite e stabilire il grado di indipendenza del riferimento. La calibrazione della risposta strumentale resta distinta.'}
)
foreach($byAxis in $matrix.evidenceByAxis){
    if(@($matrix.openAxes | Where-Object id -eq $byAxis.axis).Count -ne 1){throw "Asse sconosciuto: $($byAxis.axis)"}
    $name=$byAxis.axis.Split('/')[0]
    $family=@($matrix.families|Where-Object family -eq $name)
    if($family.Count -ne 1){throw "Famiglia non riconciliata: $name"}
    $family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$byAxis.reviewedEvidence
}
$data=$matrix|ConvertTo-Json -Depth 20
$fp=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {$b=[Text.UTF8Encoding]::new($false).GetBytes($data+[char]10);$fp.Write($b,0,$b.Length)} finally {$fp.Dispose()}
