param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='65191ae76ae59ab88ea330eee26833799b671860'
$base='docs/bkl046-evidenze-native-20261201'
function Read-Verified([string]$Remote,[string]$Local,[string]$Ref=$tip) {
    $request='repos/{0}/contents/{1}?ref={2}' -f $repo,$Remote,$Ref
    $reply=gh api $request | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64'){throw "Lettura GitHub fallita per $Remote"}
    $remoteBytes=[Convert]::FromBase64String($reply.content)
    $localBytes=[IO.File]::ReadAllBytes((Join-Path $root $Local))
    if([Convert]::ToBase64String($localBytes) -cne [Convert]::ToBase64String($remoteBytes)){throw "Byte diversi per $Remote"}
    $sha=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($remoteBytes)).ToLowerInvariant()
    [pscustomobject]@{
        Record=[ordered]@{path=$Remote;gitBlob=$reply.sha;length=$remoteBytes.Length;sha256=$sha}
        Body=([Text.Encoding]::UTF8.GetString($remoteBytes)|ConvertFrom-Json -AsHashtable -DateKind String)
    }
}
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v9-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v9-20261205\matrice.json'
$star=Read-Verified 'docs/bkl046-m42-45ori-riferimento-brillante-20261205/sintetica-a.json' 'BKL046-M42-45Ori-riferimento-brillante-20261205\sintetica-a.json'
$photo=Read-Verified 'docs/bkl046-m42-gaiadr4-residuo-massimo-20261205/riscontro.json' 'BKL046-M42-GaiaDR4-residuo-massimo-20261205\riscontro.json'
$sky=Read-Verified 'docs/bkl046-30dor-a826-oh-sensibilita-ifu-20261205/riscontro.json' 'BKL046-30Dor-A826-OH-sensibilita-IFU-20261205\riscontro.json'
$matrix=$previous.Body
if($previous.Record.sha256 -cne 'd6c919deb451a698282ccdee0343ca9d35cc345b154b090120b06d10749dbef3' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
if($star.Record.sha256 -cne '5c23e1bc2b46d9b0caf638374f26b0eb3341e953f662d55be69725acdcf7911b' -or
   $photo.Record.sha256 -cne '030dcee9de762ff07d402666b45de6dde1787f759889fffea5f534c7134f100d' -or
   $sky.Record.sha256 -cne 'a90b653d1efb7d299fcc9bc83d9a8c86af03e857671c32ad58b4b0da87a9b164' -or
   $star.Body.result.source_id -ne 3209571889994878336 -or
   [Math]::Abs($star.Body.result.DR4_Jkc_mag_B - 5.483) -ge 0.012 -or
   [Math]::Abs($star.Body.result.DR4_Jkc_mag_V - 5.234) -ge 0.012 -or
   $photo.Body.scientificClosures -ne 0 -or $sky.Body.scientificEquivalenceVerified -ne $false -or
   $sky.Body.subsetsAreSensitivityTestsNotReplicates -ne $true -or $sky.Body.comparisons.Count -ne 10){
   throw 'Nuove evidenze difformi.'
}
foreach($comparison in $sky.Body.comparisons.Values){
    foreach($metric in 'central','centralMinusMeanSidebandMedians'){
        $test=$comparison[$metric].omit4
        if($test.subsets -ne 10626 -or $test.positive -ne $test.subsets){throw 'Sensibilità IFU difforme.'}
    }
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V10'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$add=@(
 [ordered]@{axis='CFA_DITHER_DRIZZLE/2';reviewedEvidence=@($star.Record,$photo.Record)
  measuredDomain='Controllo fotometrico esterno B/V sul massimo residuo nella coorte M42 e ricerca di sorgenti Gaia nel vicinato.'
  supported='La fotometria sintetica di 45 Orionis differisce dal riferimento Tycho-2 di meno di 0,012 mag in B e in V. Le sorgenti Gaia vicine nel raggio di 9 px forniscono in G circa lo 0,24% del flusso della sorgente.'
  remaining='Verificare linearità, trasformazione nelle bande CFA, risposta del sistema ottico, flat e confronto a scala comune negli output PixInsight e su una coorte indipendente.'}
 [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($sky.Record)
  measuredDomain='Quattro pose A826. Sensibilità dei dieci confronti OH eliminando interi IFU.'
  supported='Il segno resta positivo in ogni confronto su tutte le 10.626 combinazioni che omettono quattro IFU, anche sottraendo le bande laterali.'
  remaining='Legare il residuo alle riduzioni cielo e scipost reali e confrontare cinque cubi. I sottoinsiemi misurano sensibilità al campionamento e condividono i dati.'}
)
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$add
foreach($entry in $add){
    if(@($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
    $name=$entry.axis.Split('/')[0]
    $family=@($matrix.families|Where-Object family -eq $name)
    if($family.Count -ne 1){throw 'Famiglia non riconciliata.'}
    $family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$entry.reviewedEvidence
}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}