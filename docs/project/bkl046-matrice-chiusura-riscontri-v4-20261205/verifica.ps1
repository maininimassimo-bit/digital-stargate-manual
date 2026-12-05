param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='fadba7ff3a34b3366d2edd13ceba20f5ecea408a'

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

$previous=Read-Project 'BKL046-matrice-chiusura-riscontri-v3-20261204' 'matrice.json' '8c63ac7b11c606fdd06fe752d4e5de69f4acfa99b1261c22b0e0f278afac7d78'
$channel=Read-Project 'BKL046-30Dor-A826-supporto-per-canale-20261205' 'riscontro.json' 'c6b700ec69889d584ebdd1867013614fcecbcaefc3fb3b91b6ad1fbfde53eeb1'
$nitrogen=Read-Project 'BKL046-30Dor-A826-allineamento-NII-20261205' 'riscontro.json' '088d157457c144ead302e793acd1739a62d7bf7a64091524a29a136aed6abf45'
$cohort=Read-Project 'BKL046-F656N-NGC6440-coorte-due-chip-20261205' 'riscontro.json' 'df5e05bead72a0ac79930247b4ca9a276314517e4217fec7930c3bc38a5d5809'
$transfer=Read-Project 'BKL046-F656N-NGC6440-intervalli-UVIS1-20261205' 'riscontro.json' '05a6f0d4b50ec34d3e2da766a1d785c400d83d3c8b728b4b06b93a1823d97c6e'
$pilot=Read-Project 'BKL046-F656N-NGC6440-intervalli-distinti-UVIS1-20261205' 'riscontro.json' '589b97911c804b83e95fb3900d5d5e9d574bdbbb049cbe941f355c63878588c9'

if($channel.Body.scientificEquivalenceVerified -ne $false -or
   $channel.Body.results['bilinear/2/target25'].perChannel.above -ne 4 -or
   $nitrogen.Body.scientificEquivalenceVerified -ne $false -or $nitrogen.Body.hAlphaTrained -ne $false -or
   $cohort.Body.uvIs2RowsReproduced -ne 420 -or $cohort.Body.summary.uvis1.pairsWithThreeCleanGroupsAtThreshold -ne 6 -or
   $transfer.Body.pairs.Count -ne 6 -or $transfer.Body.sharedGaiaIDs -ne 0 -or $transfer.Body.maskedCoverageMeasured -ne $false -or
   $pilot.Body.models.gauss.calibration.n -ne 30 -or $pilot.Body.models.moffat.test.n -ne 21 -or
   $pilot.Body.productionSelected -ne $false -or $pilot.Body.scientificClosures -ne 0){
    throw 'Una condizione dei riscontri è cambiata.'
}
$matrix=$previous.Body
if($matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
    @($matrix.openAxes | Where-Object open -ne $true).Count -or
    @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
    @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0){
    throw 'La matrice di partenza non ha lo stato atteso.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V4'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$additions=@(
    [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($channel.Record,$nitrogen.Record)
        measuredDomain='Quattro ritagli storici MUSE A826, cubo combinato, contrasti su cinque canali e controllo spaziale con due righe [N II].'
        supported='Il contrasto A826 resta in parte fuori dall''inviluppo delle pose anche quando ciascun canale può usare un insieme di pose diverso. Nella griglia spaziale provata il segno H-alfa persiste.'
        remaining='Convergenza del modello del cielo, post-elaborazione delle quattro pose, verifica dei pesi del drizzle con tabelle di pixel effettive e confronti indipendenti e nativi.'}
    [ordered]@{axis='FILTER_COLOR/3';reviewedEvidence=@($cohort.Record,$transfer.Record)
        measuredDomain='Esposizioni F656N di NGC 6440 su due chip e sei coppie rileggibili su UVIS1 con stelle Gaia estranee al catalogo 30 Dor.'
        supported='I ritagli integri consentono il confronto delle fasce di rapporto fotometrico dopo il trasferimento. Le fasce calibrate hanno copertura osservata più alta e punteggio d''intervallo peggiore.'
        remaining='Verificare soglie di precisione, trasferibilità su campioni confermativi, effetti del fondo e della risposta, classi mascherate e misura nativa.'}
    [ordered]@{axis='NOISE_FLUX/2';reviewedEvidence=@($transfer.Record,$pilot.Record)
        measuredDomain='Sorgenti con ritagli integri su UVIS1, trasferimento intercampo e prova locale di NGC 6440 su 30 ID di calibrazione e 21 di verifica con visite distinte.'
        supported='Il rango 30 delle fasce stimate localmente include tutte le 21 osservazioni di verifica per entrambe le forme di profilo. Le fasce nominali restano più favorevoli in punteggio medio.'
        remaining='Validare copertura e precisione con prove prospettiche, acquisizioni indipendenti e casi con pixel mascherati, mantenendo i fallimenti e la verifica nativa.'}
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
