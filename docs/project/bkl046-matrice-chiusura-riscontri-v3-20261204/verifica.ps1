param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='af20e7ecf5dbe0af6121df4aea80eaad9bb9a0ab'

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

$previous=Read-Project 'BKL046-matrice-chiusura-riscontri-v2-20261204' 'matrice.json' 'a00162762e0e93719015c692568597cefa5b799df45dacf428ae97fae77f5177'
$m42=Read-Pin 'docs/bkl046-evidenze-native/cfa-m42-controllo-originali/riscontro-registro-flusso.json' 'BKL046-M42-registro-flusso-fotometria-incrociata-20261204\riscontro-incrociato.json' 'bc704a2425af012df49826b69fa9e6aed2a802e5684b95f48cda9027c0a1e9cb'
$drizzle=Read-Project 'BKL046-Drizzle-fase-confronto-riferimenti-20261204' 'riscontro.json' '210c4783bef6065d62f551422aec602bc3e5a0ee2b198e4b4d95ef33a3247fa6'
$stage=Read-Project 'BKL046-Orion-F658N-stage-candidata-R4-20261204' 'collaudo.json' 'b8cbba4165bccb24e73510fe8f9d3e2a2d1b0738c672e7557fb056ae8c8ead1d'
$ticket=Read-Project 'BKL046-Orion-F658N-ticket-candidata-R4-20261204' 'riscontro.json' '934ef9cc0b63640b7852d070a6a91f3095fbdb890e295ec72b85a02dc9a58c9a'
$dor=Read-Pin 'docs/project/30dor-nuclei-emissione-appaiati-20261204/riscontro-iniezioni.json' 'BKL046-30Dor-nuclei-emissione-appaiati-20261204/riscontro-iniezioni.json' '55fd95933dfee98357ebe8cdaf940cebf678ac974284e072aed616a8dceb00bb'
$wfc=Read-Project 'BKL046-SPCC-WFC3-covarianza-colori-versioni-20261204' 'riscontro.json' '8e07a86544fa053e2a093329f544ecb48363ee306cc7dbd8189f8f9b3ff13325'
$pair=Read-Project 'BKL046-NGC1850-MUSE-contributi-stelle-20261204' 'riscontro.json' 'd80e98b4061fc1b130a85eabba6c4e37c5ac7444d8a936403f0a9f526b9296ba'
$archive=Read-Project 'BKL046-NGC1850-archivi-impronta-coppia-20261204' 'riscontro.json' 'dfa381bd0096ed2f48be7ddf1f7e68711006c22895202e6510f17cd891835d14'
$wifes=Read-Project 'BKL046-NGC1850-WiFeS-copertura-coppia-20261204' 'riscontro.json' '63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d'

$comparison=@($pair.Body.comparisons | Where-Object { $_.first -like '2020-12-18T*' -and $_.second -like '2021-02-06T*' })
if($m42.Body.frames -ne 16 -or $m42.Body.heldoutSources -ne 24 -or
   $stage.Body.assetCount -ne 20 -or $stage.Body.admissionRequested -ne $false -or
   $stage.Body.pixInsightStarted -ne $false -or
   $ticket.Body.nativeStageAssetsReadBack -ne $stage.Body.assetCount -or
   $ticket.Body.productionTicketIssued -ne $false -or $ticket.Body.pixInsightStarted -ne $false -or
   $ticket.Body.rejections.actualRetainedMars -cne 'TICKET_RESERVATION_RETAINED_OR_INVALID' -or
   $dor.Body.commonPSFQualified -ne $false -or
   $wfc.Body.replayedCentralFluxCount -ne 54 -or
   $comparison.Count -ne 1 -or $comparison[0].panels.fixed.larger617 -ne 0 -or
   $archive.Body.esoBothPositions.rowCount -ne 20 -or $archive.Body.mastExpandedCenterSearch.rowCount -ne 127 -or
   $archive.Body.independentSpectrumVerified -ne $false -or
   $wifes.Body.actualCubeVerified -ne $false){
    throw 'Una condizione del riscontro scientifico o operativo è cambiata.'
}
foreach($entry in $m42,$drizzle,$dor,$wfc,$pair,$archive,$wifes){
    if($entry.Body.scientificClosures -ne 0){
        throw 'Promozione scientifica inattesa.'
    }
}
$matrix=$previous.Body
if($matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
    @($matrix.openAxes | Where-Object open -ne $true).Count -or
    @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
    @($matrix.families | Where-Object state -ne 'OPEN').Count){
    throw 'La matrice di partenza non ha lo stato atteso.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261204_V3'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$additions=@(
    [ordered]@{axis='CFA_DITHER_DRIZZLE/2';reviewedEvidence=@($m42.Record,$drizzle.Record)
        measuredDomain='16 pose CFA M42 con 24 stelle riservate, riferimento Gaia e prove di fase su Orion/N11B.'
        supported='Registrazione e misure appaiate offline. Il residuo Gaia ha scarso potere predittivo nel campione M42. Le fasi Drizzle selezionate hanno segno opposto entro il banco.'
        remaining='Misurare gli effetti con Drizzle nativo sul dominio congelato, incluse incertezza, fallimenti e condizioni al bordo.'}
    [ordered]@{axis='CFA_DITHER_DRIZZLE/3';reviewedEvidence=@($stage.Record,$ticket.Record)
        measuredDomain='Candidata Orion F658N, 20 oggetti su due stage di prova e controlli negativi del ticket.'
        supported='Asset e controlli del ticket verificati offline. Il ticket rifiuta la prenotazione MARS trattenuta.'
        remaining='Ottenere ammissione canonica e acquisire un rapporto nativo con finestra e processo originali, artefatti, uscita e incertezze.'}
    [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($dor.Record)
        measuredDomain='Controlli e iniezioni sulle mappe H-alfa archiviate di 30 Dor.'
        supported='La sensibilità delle iniezioni varia con ampiezza e larghezza del profilo nelle mappe esaminate.'
        remaining='Qualificare PSF e fondo sulla misura fisica indipendente e verificare la routine nativa su tutto il dominio.'}
    [ordered]@{axis='FILTER_COLOR/4';reviewedEvidence=@($wfc.Record,$pair.Record,$archive.Record,$wifes.Record)
        measuredDomain='Coorte fotometrica WFC3, confronti MUSE e metadati di copertura indipendente per NGC 1850.'
        supported='Le covarianze cambiano la stima di incertezza del rapporto. Il confronto del 18 dicembre attribuisce alla 61 lo scarto relativo maggiore rispetto ai controlli dello stesso strumento.'
        remaining='Ottenere spettri indipendenti di 61 e 617 o riferimenti equivalenti, verificare WCS/PSF e propagare le sistematiche assolute.'}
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


