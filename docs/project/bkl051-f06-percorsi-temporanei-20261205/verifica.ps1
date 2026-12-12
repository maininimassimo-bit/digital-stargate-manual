param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or (Test-Path -LiteralPath $Report)) {
    throw 'Contesto di esecuzione inatteso.'
}

$root = 'O:\BKL051-M51-F06-candidata-ingresso-operativo-20261204'
$mat = 'O:\BKL051-M51-F06-materiale-20261204\output'
$subject = Get-FileHash -LiteralPath (Join-Path $root 'review-subject.json')
if ($subject.Hash -ine '3A8E3C275A9F63F0FBCDA3F1952E90A6B3CCDD52FF916818EDB814B871970FD3') {
    throw 'Soggetto installato difforme.'
}

$spawnPath = Join-Path $root 'package\tools\scientific_transients\native_linear_supervisor.py'
$spawnSource = Get-Content -Raw -LiteralPath $spawnPath
$spawn = [regex]::Match($spawnSource, 'return subprocess\.Popen\(\[[\s\S]*?stderr=subprocess\.DEVNULL\)')
if (!$spawn.Success -or $spawn.Value -notmatch 'cwd=work' -or $spawn.Value -match '\benv=') {
    throw 'Il percorso di avvio non corrisponde alla lettura attesa.'
}
$settings = Join-Path $env:APPDATA 'Pleiades\core-001-pxi.settings'
$raw = [IO.File]::ReadAllText($settings)
$swaps = @([regex]::Matches($raw,'<v\s+k="SwapDirectory[0-9]{3}"\s+t="s">([^<]+)</v>') |
    ForEach-Object { [Web.HttpUtility]::HtmlDecode($_.Groups[1].Value) })
if ($swaps.Count -ne 1 -or $swaps[0].Replace('/','\') -ine $env:TEMP -or $env:TEMP -ine $env:TMP) {
    throw 'I percorsi configurati richiedono un nuovo riscontro.'
}
$runtimeDrive = [IO.Path]::GetPathRoot($env:TEMP)
$outputDrive = [IO.Path]::GetPathRoot((Get-Item -LiteralPath $mat).FullName)
if ($runtimeDrive -ine 'C:\' -or $outputDrive -ine 'O:\') { throw 'Volumi inattesi.' }
$result = [ordered]@{
  schema = 'BKL051_F06_TEMPORARY_STORAGE_LOCATIONS_V1'
  subjectSha256 = $subject.Hash.ToLowerInvariant()
  nativeSpawnModuleSha256 = (Get-FileHash -LiteralPath $spawnPath).Hash.ToLowerInvariant()
  nativeChildWorkingDirectoryIsBoundAttempt = $true
  nativeSpawnOverridesEnvironment = $false
  observedDsgSetupTempAndTmpDrive = $runtimeDrive.TrimEnd('\')
  observedPixInsightUserSwapDrive = $runtimeDrive.TrimEnd('\')
  configuredSwapAndObservedEnvAgree = $true
  candidateOutputDrive = $outputDrive.TrimEnd('\')
  volumeFreeBytes = [ordered]@{
    c = [IO.DriveInfo]::new($runtimeDrive).AvailableFreeSpace
    o = [IO.DriveInfo]::new($outputDrive).AvailableFreeSpace
  }
  candidateProcessEnvironmentVerified = $false
  actualNativeScratchMeasured = $false
  admissionRequested = $false
  settingsWritten = $false
}
$bytes = [Text.Encoding]::UTF8.GetBytes(($result | ConvertTo-Json -Depth 4) + [Environment]::NewLine)
$f = [IO.File]::Open($Report,'CreateNew','Write','None')
try { $f.Write($bytes,0,$bytes.Length) } finally { $f.Dispose() }
$result | ConvertTo-Json -Compress -Depth 4
