param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='be7649fb105540c6408f11ca83b09999ef656bdc'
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
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v11-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v11-20261205\matrice.json'
$centroids=Read-Verified 'docs/project/bkl046-ngc288-terza-posa-epsf-sm3-20261205/maschera.json' 'BKL046-NGC288-terza-posa-ePSF-SM3-20261205\maschera.json'
$lineage=Read-Verified 'docs/project/bkl046-ngc288-terza-posa-provenienza-dq-20261205/riscontro.json' 'BKL046-NGC288-terza-posa-provenienza-DQ-20261205\riscontro.json'
$seed=Read-Verified 'docs/project/bkl046-ngc288-terza-posa-replay-drizzlepac-20261205/seed/seed-riscontro.json' 'BKL046-NGC288-terza-posa-replay-DrizzlePac-20261205\seed-riscontro.json'
$matrix=$previous.Body
if($previous.Record.sha256 -cne 'cadc744fe9cc8f9ad40f86311d218294f16f99338dc02f636fd498b9ac2de030' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
if($centroids.Record.sha256 -cne '3ecc75fbbddfec154601dc33a44d39356db6862e7db569b99bf78eead329583c' -or
   $lineage.Record.sha256 -cne 'ccbe9baf1f271d63d71a727a38e8bae7406a6b0c0e39937e8054e65cc6ac0fd0' -or
   $seed.Record.sha256 -cne '338b157739e31df64a0b50fcda0855f355ebade9e1242b3c8e8332b2372b1d8d' -or
   $centroids.Body.photometryMeasured -ne $false -or $lineage.Body.physicalAttributionForEachPixel -ne $false -or
   $seed.Body.executed -ne $false -or $seed.Body.readbackAll -ne $true -or $seed.Body.memberCount -ne 142){
   throw 'Nuove evidenze difformi.'
}
$peaks=@(foreach($chip in $centroids.Body.chips){ $chip.targetsWithProjectionOnChip })
if($peaks.Count -ne 9 -or @($peaks | Where-Object {$_.status -cne 'SHORT_SUPPORT_REJECTED' -or $_.peakFlag -ne 4096}).Count){
  throw 'Coorte fotometrica difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V12'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$add=@(
 [ordered]@{axis='SATURATION_BLEND/1';reviewedEvidence=@($centroids.Record,$lineage.Record,$seed.Record)
  measuredDomain='Terza posa breve NGC 288. Confronto centroide a momento/ePSF su supporto comune, lettura RAW/FLT/FLC e preparazione del replay dither.'
  supported='La coorte astrometrica comune è sotto il limite di 0,75 px con ePSF. I nove picchi proiettati falliscono il controllo con la DQ originale. Il bit 4096 è assente nel RAW e presente nel FLT e nel FLC ai nove picchi; i log documentano il passaggio AstroDrizzle.'
  remaining='Eseguire il replay dei cinque FLC, confrontare maschere e picchi reali e distinguere la provenienza del flag dalla sua validità fisica. Resta necessario il confronto nativo PixInsight.'}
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