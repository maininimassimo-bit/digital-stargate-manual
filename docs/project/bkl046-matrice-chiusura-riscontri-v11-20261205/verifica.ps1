param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='2ea4c13a241659a45c9719edd0b8bcd1be396cae'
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
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v10-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v10-20261205\matrice.json'
$intermediate=Read-Verified 'docs/project/bkl046-ngc288-calacs-intermedi-timeout-20261205/riscontro.json' 'BKL046-NGC288-CALACS-intermedi-timeout-20261205\riscontro.json'
$matched=Read-Verified 'docs/project/bkl046-ngc288-flt-flc-fotometria-breve-20261205/riscontro.json' 'BKL046-NGC288-FLT-FLC-fotometria-breve-20261205\riscontro.json'
$repeats=Read-Verified 'docs/project/bkl046-ngc288-ripetibilita-flt-flc-supporto-comune-20261205/riscontro.json' 'BKL046-NGC288-ripetibilita-FLT-FLC-supporto-comune-20261205\riscontro.json'
$matrix=$previous.Body
if($previous.Record.sha256 -cne '3bae7ed7352ca18535ca20ef0b75bf8e8dbbb4d04352c483cf1b0f8fa0cfe4be' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
if($intermediate.Record.sha256 -cne '4c53fe644e442ca98377b3933f31c74e498312131ccc2cd51d5710ae70ff37ec' -or
   $matched.Record.sha256 -cne '2f98bd831cc791eeb49a44c01c6754fad8ed0b20944c777116e6c8ec6bfe07f4' -or
   $repeats.Record.sha256 -cne '42fd80230ccc0f5e3feea009d48b8cd705089387429a133e0de59c6f9999fe48' -or
   $intermediate.Body.historicalTimeouts -ne 4 -or $intermediate.Body.completeCalacsOutputs -ne 0 -or
   $matched.Body.sourceExposurePairs -ne 24 -or @($repeats.Body.summary|Where-Object {!$_.clear4096 -and $_.starsWithBothBackgrounds}).Count -or
   @($intermediate.Body.scientificClosure,$matched.Body.scientificClosure,$repeats.Body.scientificClosure | Where-Object {$_ -ne $false}).Count){
  throw 'Nuove evidenze difformi.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V11'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$add=@(
 [ordered]@{axis='SATURATION_BLEND/1';reviewedEvidence=@($intermediate.Record,$matched.Record,$repeats.Record)
  measuredDomain='NGC 288, due pose ACS/F606W da 10 s e 12 stelle. Intermedi CALACS e confronto FLT/FLC MAST con supporto identico nei quattro prodotti.'
  supported='Gli intermedi SCI/ERR/DQ delle due varianti coincidono su 100.663.296 campioni. A raggio 12 px e maschera condizionale 4096, sei stelle hanno supporto comune; lo scarto massimo tra pose cala con FLC e la variazione mediana dello scarto assoluto per stella è +0,157 punti percentuali.'
  remaining='Separare la validità dei flag e le misure di CTE da quella del recupero delle pose lunghe; acquisire riferimento indipendente e confronto PixInsight nel dominio congelato.'}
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