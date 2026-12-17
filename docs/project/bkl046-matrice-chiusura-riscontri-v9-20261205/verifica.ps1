param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='95af6bd3b92c761af2ee3377d97623447c662784'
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
function Read-New([string]$Folder,[string]$Name,[string]$File='riscontro.json'){
   Read-Verified "docs/$Name/$File" "$Folder\$File"
}
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v8-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v8-20261205\matrice.json'
$flux=Read-New 'BKL046-CFA-M42-Square-flusso-appaiato-20261205' 'bkl046-cfa-m42-square-flusso-appaiato-20261205'
$background=Read-New 'BKL046-CFA-M42-Square-fondo-20261205' 'bkl046-cfa-m42-square-fondo-20261205'
$oh=Read-Verified 'docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205/rollup-24-a.json' 'BKL046-30Dor-A826-OH-quattro-pose-20261205\rollup-24-a.json'
$poses=Read-Verified 'docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205/riscontro-quattro-pose-complete.json' 'BKL046-30Dor-A826-OH-quattro-pose-20261205\riscontro-quattro-pose-complete.json'
$matrix=$previous.Body
if($previous.Record.sha256 -cne '833e3475ea15f58ef9a99b953dd04f9551971a467aa6b98ec039cad2b5f9e798' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
if($flux.Record.sha256 -cne 'e514fe09835eadbccdf5f3976f797df524d7649a9dd62ac5051ec1844e48e01b' -or
   $background.Record.sha256 -cne '86e6f4d6bad4802231bf9e3344d7a5f731a338cb0c21c4fa3f7db0ee19477390' -or
   $oh.Record.sha256 -cne '2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7' -or
   $poses.Record.sha256 -cne '488a951c269508148acd8e1c7467d30886402d80e58e0003ce7f8a7f95f04cb5' -or
   $flux.Body.photometricReferenceIndependent -ne $false -or
   $background.Body.scientificClosures -ne 0 -or
   $oh.Body.completeIfuCoverage -ne $true -or $oh.Body.scientificEquivalenceVerified -ne $false){
    throw 'Esito dei nuovi riscontri difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V9'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$add=@(
 [ordered]@{axis='CFA_DITHER_DRIZZLE/2';reviewedEvidence=@($flux.Record,$background.Record);measuredDomain='Dati CFA originali M42. Flusso appaiato Square con supporto comune, due pixfrac e quattro stime di fondo.'
  supported='Sulle coorti condivise le stime alternative spostano il confronto per sorgente di meno di 0,49 punti percentuali; lo scarto massimo fra pixfrac arriva a 2,51% nel blu.'
  remaining='Qualificare flat e riferimento fotometrico indipendente, poi confrontare a scala comune con risultati nativi e in un campo indipendente.'}
 [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($oh.Record,$poses.Record);measuredDomain='Quattro pose A826 con base scibasic archiviata e 24 IFU confrontati sul segno del residuo OH.'
  supported='Il contrasto scienza meno cielo nella banda centrale mantiene mediana positiva in tutte le pose. Il controllo su supporto comune non prova equivalenza dei cubi.'
  remaining='Verificare il risultato reale del cielo, completare quattro scipost e confrontare cinque cubi reali prima di attribuire il residuo.'}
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