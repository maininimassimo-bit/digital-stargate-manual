param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$root='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=Join-Path $root 'active.json'
$reservation='fe07f35f-ab77-430a-87b7-a529f2187768'
$serviceName='DSGMarsPjsrIssuer'
$sha256='DD924326222921E870FF0D2DFEB41D82F353358127F3F5000EA76C7ED24107A9'
if((Get-FileHash -LiteralPath $active).Hash -cne $sha256){throw 'Il registro R4 e cambiato.'}
$record=Get-Content -Raw -LiteralPath $active|ConvertFrom-Json -DateKind String
if($record.reservation -cne $reservation){throw 'Prenotazione R4 difforme.'}
$boundUtc=[DateTimeOffset]::Parse($record.startedUTC,[Globalization.CultureInfo]::InvariantCulture).UtcDateTime
$oldest=Get-WinEvent -LogName System -Oldest -MaxEvents 1
if($oldest.TimeCreated.ToUniversalTime() -gt $boundUtc){throw 'Il registro System non copre la finestra.'}
$events=@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Service Control Manager'})
$names=[regex]::new('DSGMarsPjsrIssuer|DSG[ ._-]*MARS[ ._-]*PJSR','IgnoreCase')
$issuerEvents=@($events|Where-Object {$names.IsMatch(($_.Properties.Value -join ' '))})
$since=@($events|Where-Object {$_.TimeCreated.ToUniversalTime() -ge $boundUtc})
$eligible=@($issuerEvents|Where-Object {$_.TimeCreated.ToUniversalTime() -ge $boundUtc})
$history=@($issuerEvents|Sort-Object TimeCreated|ForEach-Object {
    [ordered]@{
        eventId=$_.Id
        recordId=$_.RecordId
        utc=$_.TimeCreated.ToUniversalTime().ToString('o')
        seenSinceR4Start=$_.TimeCreated.ToUniversalTime() -ge $boundUtc
    }
})
$service=Get-CimInstance Win32_Service -Filter "Name='$serviceName'"
if((Get-FileHash -LiteralPath $active).Hash -cne $sha256){throw 'Il registro R4 e cambiato durante la rilettura.'}
$result=[ordered]@{
    schema='BKL046_MARS_V12_WINDOWS_SCM_PASSIVE_AUDIT_V1'
    reservation=$reservation
    r4RecordSha256=$sha256.ToLowerInvariant()
    reservationStartUtc=$boundUtc.ToString('o')
    systemLogOldestUtc=$oldest.TimeCreated.ToUniversalTime().ToString('o')
    scmEventsSinceStart=$since.Count
    issuerEventsSinceStart=$eligible.Count
    issuerNamedEvents=$history
    systemScmStateChangesSinceStart=@($since|Where-Object Id -eq 7036).Count
    currentIssuerState=$service.State
    currentIssuerProcessId=$service.ProcessId
    currentIssuerStartMode=$service.StartMode
    releaseExists=Test-Path -LiteralPath (Join-Path $root "$reservation-released.json")
    protectedBootstrapReadbackEstablished=$false
    admissionRequested=$false
    nativeTrialStarted=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 6)+[char]10)
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
$result|ConvertTo-Json -Depth 6
