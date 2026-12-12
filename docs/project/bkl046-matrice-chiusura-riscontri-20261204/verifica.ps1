param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$r='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='8dfb16e43053c5f185b22ec73dc80796005add26'
$prefix='docs/bkl046-evidenze-native-20261201'
function Read-Remote([string]$File){
    $response=gh api "repos/$repo/contents/$($File)?ref=$tip"
    if($LASTEXITCODE){throw "Errore GitHub $File"}
    $item=$response|ConvertFrom-Json
    $bytes=[Convert]::FromBase64String($item.content)
    [ordered]@{path=$File;gitBlob=$item.sha;length=$bytes.Length;
                sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant();
                body=$bytes}
}
function Pin-Mirror([string]$Path,[string]$Local,[string]$Pin){
    $row=Read-Remote $Path
    $localBytes=[IO.File]::ReadAllBytes((Join-Path $r $Local))
    if($row.sha256 -cne $Pin -or [Convert]::ToBase64String($row.body) -cne [Convert]::ToBase64String($localBytes)){
        throw "Copia remota e archivio difformi $Path"
    }
    $row.Remove('body')
    $row
}

$base='BKL046-matrice-chiusura-v697\matrice-v697.json'
$baseRecord=Pin-Mirror 'docs/project/bkl046-matrice-chiusura-v697/matrice-v697.json' $base 'c53040aa257f3ff0021b586623329af281c99f78c5a2e7e987a73e3bc14c106d'
$matrix=Get-Content -LiteralPath (Join-Path $r $base) -Raw | ConvertFrom-Json
$old='DSG-conoscenza-GO9433-N11B-v14-20261204\conoscenza.json'
$knowledgeRecord=Pin-Mirror "$prefix/DSG-conoscenza-GO9433-N11B-v14-20261204/conoscenza.json" $old 'ce4f9fbf8ae08f9bedf8ed44178685910e8f261f823ae8c54fc284c6156254ab'
$knowledge=Get-Content -LiteralPath (Join-Path $r $old) -Raw|ConvertFrom-Json
$axes=@($matrix.openAxes | ForEach-Object id)
$owner=@($matrix.openOwnerCriteria | ForEach-Object id)
if(@(Compare-Object $axes $knowledge.matrix.openAxisIds).Count -or
   @(Compare-Object $owner $knowledge.matrix.openFinalCriterionIds).Count){throw 'Identificativi del registro difformi'}
if($axes.Count -ne 25 -or $owner.Count -ne 19 -or $matrix.families.Count -ne 7 -or
   @($matrix.openAxes|Where-Object {$_.open -ne $true}).Count){throw 'Stato della matrice inatteso'}
$map=[ordered]@{
 CFA_DITHER_DRIZZLE=@{ paths=@('docs/bkl046-evidenze-native/cfa-ic1805-gaia-predicibilita-20261203/README.md','docs/bkl046-evidenze-native/cfa-ic1805-gaia-trasferimento-kernel-20261203/README.md'); next='Campo indipendente con riferimenti astrometrici; separare errore di registrazione, risposta fotometrica e rigetto; verifica nativa a scala comune.' }
 DIFFUSE_BACKGROUND=@{ paths=@('docs/project/30dor-anelli-radiali-20261204/riscontro.json','docs/project/30dor-maschera-residui-negativi-20261204/riscontro.json'); next='Usare un campo riservato con riferimenti per fondo e flusso diffuso; fissare la copertura e confrontare i rami nativi applicabili.' }
 FILTER_COLOR=@{ paths=@('docs/project/bkl046-spcc-ngc1850-spettro-pubblicato-v698/README.md','docs/project/bkl046-ngc1850-muse-visite-estese-20261203/README.md'); next='Ottenere lo spettro 617 oppure un riferimento equivalente con provenienza verificata e confrontare SPCC con risposta del sistema e incertezza.' }
 NOISE_FLUX=@{ paths=@('docs/bkl046-evidenze-native/rendiconto-cfa-rumore-saturazione-20261203/criteri.json'); next='Stimare copertura e dipendenza degli intervalli di flusso su visite disgiunte con riferimento fisico; verificare i processi nativi.' }
 PSF_PIXEL=@{ paths=@('docs/project/30dor-residui-stellari-firmati-20261204/riscontro.json','docs/project/30dor-maschera-residui-negativi-20261204/riscontro.json'); next='Qualificare la PSF del prodotto sottratto da sorgenti di emissione o kernel di riduzione; misurare errori e incertezza fuori campione.' }
 SATURATION_BLEND=@{ paths=@("$prefix/BKL046-GO9433-compagne-note-controlli-20261204/riscontro.json","$prefix/BKL046-GO9433-cinque-picchi-iniezioni-20261204/riscontro.json"); next='Usare pose corte e lunghe con flag fisici; misurare falsi sdoppiamenti e mancati recuperi su campioni riservati.' }
 VERSION_BACKEND=@{ paths=@("$prefix/DSG-conoscenza-GO9433-N11B-v14-20261204/conoscenza.json"); next='Attestare fiducia e firmare il soggetto operativo della transizione MARS; eseguire commissioning, riconciliare R4 e ottenere ammissione; osservare Qt, custodia, uscita e output nativi.' }
}
$families=@(foreach($row in $matrix.families){
    $entry=$map[$row.family]
    if(!$entry){throw "Famiglia non riconciliata $($row.family)"}
    $links=@(foreach($path in $entry.paths){$e=Read-Remote $path; $e.Remove('body'); $e})
    [ordered]@{family=$row.family; axes=$row.axes; state='OPEN'; reviewedEvidence=$links; outstandingVerification=$entry.next}
})
$record=[ordered]@{
    schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261204_V1'
    sourceMatrix=$baseRecord;knowledge=$knowledgeRecord;githubReadBackTip=$tip
    counts=$knowledge.matrix.counts;openAxes=$matrix.openAxes;openOwnerCriteria=$matrix.openOwnerCriteria
    families=$families
    readonlyPublication=[ordered]@{verifiedRemoteOriginals=$knowledge.delivery.verifiedRemoteOriginals;
        residualOriginalsArchivedOnH=$knowledge.delivery.residualOriginalsArchivedOnH;fullRemoteReconstruction=$false}
    scientificClosures=0;criteriaPromoted=0
}
$json=$record|ConvertTo-Json -Depth 20
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes($json+[char]10);$stream.Write($data,0,$data.Length)}finally{$stream.Dispose()}