param([Parameter(Mandatory)][string]$OutputDirectory)

$ErrorActionPreference = 'Stop'
$root = 'U:\coordinatore-r4-bkl046'
$repo = 'maininimassimo-bit/digital-stargate-manual'
$head = 'bafc81edf7f2eb55338e3143c5cd9b22f99ab84a'
$prefix = 'docs/bkl046-evidenze-native'
$baseline = Join-Path $root 'BKL046-requisiti-residui-v80.zip'
$archiveHash = '37ef58fedba1b803713903b9b1e37f78bb43cc11c9f6d12fc5245edd4423ba71'
if ((Get-FileHash $baseline).Hash -ine $archiveHash) { throw 'Registro sorgente cambiato' }
$zip = [IO.Compression.ZipFile]::OpenRead($baseline)
try {
  $reader = [IO.StreamReader]::new($zip.GetEntry('replay/rendiconto-VM-v80.json').Open())
  try { $register = $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable } finally { $reader.Dispose() }
} finally { $zip.Dispose() }
if ($register.axes.Count -ne 25 -or $register.ownerCriteria.Count -ne 19) { throw 'Dominio sorgente incompleto' }

$sets = [ordered]@{
  continuum = @('BKL046-DeMCELS-conoscenza-continuo-20261203','BKL-046-CONOSCENZA-DEMCELS-CONTINUO.json')
  spatial = @('BKL046-30Dor-DeMCELS-robustezza-spaziale-20261203','riscontro.json')
  stellar = @('BKL046-N11-DeMCELS-PSF-stelle-comuni-20261203','riscontro.json')
  psf = @('BKL046-N11-DeMCELS-sensibilita-PSF-20261203','riscontro.json')
  api = @('BKL046-API-probe-R4-Node-Windows-v4-20261203','riscontro.json')
  custody = @('BKL046-API-probe-R4-capsule-installate-r2-20261203','riscontro.json')
  recovery = @('BKL046-MARS-v334-disposizione-canonica-20261203','riscontro.json')
  decam = @('BKL046-MARS-DECam-fascicolo-firmato-20261203','riscontro.json')
  originals = @('BKL046-conoscenza-capsula-autonoma-20261203','riscontro.json')
}
$sources = [ordered]@{}
foreach ($key in $sets.Keys) {
  $dir, $file = $sets[$key]
  $path = Join-Path (Join-Path $root $dir) $file
  $sha = (Get-FileHash -LiteralPath $path).Hash
  $mirror = Join-Path (Join-Path 'O:\' $dir) $file
  $onO = Test-Path -LiteralPath $mirror -PathType Leaf
  if ($onO -and (Get-FileHash -LiteralPath $mirror).Hash -cne $sha) { throw "Copia O: difforme $file $dir" }
  $remote = "$prefix/$($dir.Substring(7).ToLowerInvariant().Replace("installate-r2-", "installate-"))/$file"
  $lines = gh api "repos/$repo/contents/$remote" --method GET -f "ref=$head" --jq .content
  if ($LASTEXITCODE -ne 0 -or ($lines -join '') -cne [Convert]::ToBase64String([IO.File]::ReadAllBytes($path))) { throw "GitHub difforme $remote" }
  $sources[$key] = [ordered]@{ archive = $dir; path = $remote; sha256 = $sha.ToLowerInvariant(); mirrorOVerified = $onO }
}

$activation = 'BKL046-MARS-v12-attivazione-unica-20261203\attiva.ps1'
$digest = (Get-FileHash -LiteralPath $activation).Hash.ToLowerInvariant()
if ($digest -cne 'bec9a68edb67fb3cee10259c4c24174407bdd4fe6b2c559e870927ea4112643b') { throw 'Attivatore cambiato' }
$inspect = & ([scriptblock]::Create([IO.File]::ReadAllText((Get-Item -LiteralPath $activation).FullName))) -Mode Inspect | ConvertFrom-Json
$nativeCount = @(Get-Process -Name PixInsight -ErrorAction SilentlyContinue).Count
$current = (Get-FileHash -LiteralPath 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1\CURRENT.json').Hash.ToLowerInvariant()
if ($current -cne 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd') { throw 'CURRENT.json cambiato' }

$updates = [ordered]@{
  'DIFFUSE_BACKGROUND/3' = [ordered]@{ evidence = @('spatial'); limit = 'Il contrasto dipende dal supporto di apertura e fondo. Pubblicare le esclusioni e il controllo per quadrante.' }
  'FILTER_COLOR/1' = [ordered]@{ evidence = @('continuum'); limit = 'Formula pubblicata in DN, con bande e larghezze nominali e confronto per tessera. Nessuna scala di flusso assoluta.' }
  'FILTER_COLOR/3' = [ordered]@{ evidence = @('stellar','psf'); limit = "Sensibilità empirica su cinque regioni-tessera. Conservare il cambio di segno N11F e l’esclusione N11C. Serve una PSF attendibile del prodotto finale." }
  'VERSION_BACKEND/1' = [ordered]@{ evidence = @('api','custody','recovery','decam'); limit = 'Distinguere tracciamento del processo, disponibilità del registro, collaudo di replica e prova scientifica con PixInsight reale.' }
}
$axes = @($register.axes.GetEnumerator() | ForEach-Object {
  [ordered]@{ id = $_.Key; title = $_.Value.title; state = $_.Value.state
    closureCriterion = $_.Value.closureCriterion; recentEvidence = $updates[$_.Key] }
})
$owner = @($register.ownerCriteria | ForEach-Object {
  [ordered]@{ id = $_.id; state = $_.status; requirement = $_.requirement; requiredToClose = $_.requiredToClose }
})
if (@($axes | Where-Object { $_.state -ne 'OPEN' }).Count -or
    @($owner | Where-Object { $_.state -ne 'NOT_YET_SATISFIED' }).Count) { throw 'Stati inattesi' }
$report = [ordered]@{
  schema = 'BKL046_RESIDUAL_CRITERIA_DEMCELS_R4_READBACK_V1'
  sourceCommit = $head; historicalLedgerArchiveSha256 = $archiveHash
  axes = $axes; ownerCriteria = $owner; evidence = $sources
  scientificClosures = 0
  r4Readback = [ordered]@{
    host = $env:COMPUTERNAME; utc = [DateTime]::UtcNow.ToString('o')
    canonicalCurrentSha256 = $current; pixInsightObserved = $nativeCount
    marsV12 = $inspect; activationSha256 = $digest
  }
  historicalOriginals = [ordered]@{ verifiedOffline = 708; readableFromGitHub = 672; remainingForGitHubOnly = 36 }
}
$set = $OutputDirectory
$null = New-Item -ItemType Directory -Path $set
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $set 'criteri.json') -Encoding utf8NoBOM
$report.r4Readback | ConvertTo-Json -Depth 4
