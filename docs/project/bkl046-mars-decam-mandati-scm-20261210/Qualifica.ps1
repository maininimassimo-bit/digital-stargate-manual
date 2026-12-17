param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{32}$')][string]$Nonce,
    [Parameter(Mandatory=$true)][ValidatePattern('^S-1-5-21-(\d+-){3}\d+$')][string]$ObserverSid,
    [Parameter(Mandatory=$true)][string]$PackageRoot
)
$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'DECAM_SCM_QUAL_ELEVATED_REQUIRED'
}

$service = 'DSGDecamWindowQual' + $Nonce
$base = Join-Path $env:ProgramData ('DSG-DECam-R4-Window-Qualification-' + $Nonce)
$sourceRoot = (Resolve-Path -LiteralPath $PackageRoot).Path
$workspace = Split-Path -Parent $sourceRoot
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$scm = 'C:\Program Files\DSG-MARS-v12-Signer\service_scm.py'
$files = [ordered]@{
    'ricevi-mandati.cjs' = @((Join-Path $sourceRoot 'ricevi-mandati.cjs'), '6C9E07F23721C80A06C492338AAAE8E45815CB4A8222897BEF87C98C80421B6C')
    'broker_mandati.py' = @((Join-Path $sourceRoot 'broker_mandati.py'), 'BE093B4D00CFF949F26281183E6E6BC0697C63B1CF5E64E712BD5E25B717BF98')
    'cliente.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Cliente-Mandati-V4-20261210\cliente.cjs'), 'CE51AD61E77239BD4D9F40F0560753C19501A1579CA48C9FDDFD0C0DB928E2B4')
    'autorita.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Cliente-Mandati-V4-20261210\autorita.cjs'), '8EB141B800153D6F7FC1A368C627FCACF4401E111577BE2985EA04B0BCF6D1E9')
    'firmatario.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210\firmatario.cjs'), '99EEDCAD0294A8BABB744C50A18ECBC6FC294BE3886D53B2A8D6A1F179644147')
    'custodia.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Firmatario-V3-20261209\custodia.cjs'), '050EBDF1B115CFC3D5EF1902275DF3CD8FAD53DAEC0F9D2DC5968E1975E671A6')
    'chiave.cjs' = @('O:\BKL046-MARS-PJSR-chiave-servizio-v370\chiave.cjs', '04D33F601D24E17D3E490D7502C03ACB5E30D6489B31F581BA0439C5342802C5')
    'custodia_dpapi.py' = @('O:\BKL046-MARS-PJSR-chiave-servizio-v370\custodia_dpapi.py', 'EAAB417A9B3A6D2BD3164D6D7E3236C9CA25DEEB197ED5CBA0C7FA265B77D49F')
    'firma-chiusura.cjs' = @((Join-Path $sourceRoot 'firma-chiusura.cjs'), '72671CF69F56F9FD647296D57213AE7E8C66B4992278FB0AC48C069E8D1E2393')
    'verbale-chiusura.cjs' = @((Join-Path $sourceRoot 'verbale-chiusura.cjs'), 'CCBD1183579F07BC8FB1D1EFC133D8652CED2E9991D57793056E6D1BC49CDC0D')
    'testimone.py' = @((Join-Path $sourceRoot 'testimone.py'), '4A402590D82FC321A543CD1AB156F410C50A432A7894B6E72CFC5540D612A43E')
    'grafica.py' = @((Join-Path $sourceRoot 'grafica.py'), '0F733420002FEFC28413733C0D62BB28B87BDE342358D2A3A53ADB68B484BBE2')
    'firma-finestra.cjs' = @((Join-Path $sourceRoot 'firma-finestra.cjs'), 'FC0D00D5D8CBA387A7F2698B3293648A46CF6CCF3FB0E30DC9C59A2C96DCFCB4')
    'osservatore.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Canale-Osservatore-V3-20261210\osservatore.cjs'), '7BFC55A6A8B5FCB259C42E6304D3EBF73E46A36AD91B85FEB0C92E9F08DDD550')
    'finestra-prova.py' = @((Join-Path $workspace 'BKL046-MARS-DECam-chiusura-custodita-20261203\finestra-prova.py'), '4B9B7A63B911C54D14F673BFB28849BD1AEEBBB393984D2C3E2F3D71A0DBECA2')
    'osserva.py' = @((Join-Path $sourceRoot 'osserva.py'), 'DBCFDFFEB68C8C7DBEB09AFA3008BA1723F129F41228A0154C99F1EFA88CDDB7')
    'broker_pipe.py' = @((Join-Path $sourceRoot 'broker_pipe.py'), '96069C434903703F973578E83F9F59264BC596441249589B6B01363B4F9D3D73')
    'identita.py' = @('O:\BKL046-MARS-roundtrip-padre-figlio-v1\identita.py', '3EC43F484C239BDF6D002D1B455FB033BAEE84C1BA13A2BF324AA92703C15ECA')
    'pipe_avvio.py' = @('O:\BKL046-MARS-PJSR-padre-nativo-v359\pipe_avvio.py', '5866569F58D5149BABFE5BCED2C9E0F6786171B18C102C875BF788C9A1D7F98E')
}
function Verify-Pin([string]$Path, [string]$Pin) {
    if ((Get-FileHash -LiteralPath $Path).Hash -ine $Pin) { throw 'DECAM_SCM_QUAL_PACKAGE_PIN' }
}
Verify-Pin $python 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
Verify-Pin $scm '853655965770C2C0FF58975BB31226D3B1488F8A89C1649AE793FF4A5B823332'
foreach ($file in $files.Values) { Verify-Pin $file[0] $file[1] }
if ((Test-Path -LiteralPath $base) -or (Get-Service -Name $service -ErrorAction SilentlyContinue)) {
    throw 'DECAM_SCM_QUAL_ALREADY_EXISTS'
}

$hasher = [Security.Cryptography.SHA1]::Create()
try { $digest = $hasher.ComputeHash([Text.Encoding]::Unicode.GetBytes($service.ToUpperInvariant())) }
finally { $hasher.Dispose() }
$serviceSid = 'S-1-5-80-' + ((0..4 | ForEach-Object { [BitConverter]::ToUInt32($digest, 4*$_) }) -join '-')
$sc = Join-Path $env:SystemRoot 'System32\sc.exe'
$icacls = Join-Path $env:SystemRoot 'System32\icacls.exe'
function Protect-Probe([string]$Folder, [string]$ServiceAccess, [string]$ObserverAccess) {
    $item = Get-Item -LiteralPath $Folder
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'DECAM_SCM_QUAL_REPARSE' }
    $rules = @('*S-1-5-18:(OI)(CI)(F)', '*S-1-5-32-544:(OI)(CI)(F)',
        ('*'+$serviceSid+':(OI)(CI)('+$ServiceAccess+')'),
        ('*'+$ObserverSid+':(OI)(CI)('+$ObserverAccess+')'))
    $output = & $icacls $Folder '/inheritance:r' '/grant:r' @rules 2>&1
    if ($LASTEXITCODE -ne 0) { throw ('DECAM_SCM_QUAL_DIRECTORY_ACL ' + ($output -join ' ')) }
}

if (-not ('DsgDecamWindowQualificationService' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgDecamWindowQualificationService {
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenSCManager(string host, string database, uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CreateService(IntPtr scm, string name, string display, uint access, uint type, uint start, uint error,
        string command, string group, IntPtr tag, string deps, string account, string password);
    [DllImport("advapi32.dll")] static extern bool CloseServiceHandle(IntPtr handle);
    public static void Register(string name, string command, string account) {
        IntPtr scm=OpenSCManager(null,null,3);
        if(scm==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=CreateService(scm,name,name,1,16,3,1,command,null,IntPtr.Zero,null,account,null);
            if(service==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
            CloseServiceHandle(service);
        } finally { CloseServiceHandle(scm); }
    }
}
'@
}

$null = New-Item -ItemType Directory -Path $base
$created = $false
$result = $null
$failure = $null
$cleaned = $false
try {
    $worker = Join-Path $base 'testimone.py'
    $command = '"{0}" -I -S -B "{1}" service {2} {3}' -f $python,$worker,$Nonce,$ObserverSid
    [DsgDecamWindowQualificationService]::Register($service,$command,('NT SERVICE\'+$service))
    $created = $true
    Protect-Probe $base RX RX
    $serviceOutput = (New-Item -ItemType Directory -Path (Join-Path $base 'service')).FullName
    $observerOutput = (New-Item -ItemType Directory -Path (Join-Path $base 'observer')).FullName
    Protect-Probe $serviceOutput M RX
    Protect-Probe $observerOutput RX M
    foreach ($name in $files.Keys) {
        $target = Join-Path $base $name
        [IO.File]::Copy($files[$name][0], $target, $false)
        Verify-Pin $target $files[$name][1]
    }
    $null = & $sc sidtype $service restricted
    if ($LASTEXITCODE -ne 0) { throw 'DECAM_SCM_QUAL_SIDTYPE' }
    $startup = & $sc start $service
    if ($LASTEXITCODE -ne 0) { throw ($startup -join ' ') }
    $status = Join-Path $serviceOutput 'riscontro.json'
    $errorFile = Join-Path $serviceOutput 'errore.json'
    $deadline = [DateTime]::UtcNow.AddSeconds(35)
    while (!(Test-Path -LiteralPath $status) -and !(Test-Path -LiteralPath $errorFile) -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (Test-Path -LiteralPath $errorFile) { throw (Get-Content -LiteralPath $errorFile -Raw) }
    $result = Get-Content -LiteralPath $status -Raw | ConvertFrom-Json
    if ($result.session -ne 0 -or $result.restricted -ne $true -or $result.serviceSidVerified -ne $true -or
        $result.observerSession -le 0 -or $result.kernelPeerPidVerified -ne $true -or $result.responseVerified -ne $true -or
        $result.scope -cne 'SCM_LIVE_R4_WINDOW_PROOF' -or !$result.signedClose.verified -or $result.mandatePipe.acks -ne 2 -or $result.sameReadback -ne $true -or
        $result.liveReservationObservedTwice -ne $true -or $result.wrongCallerFiletimeRejected -ne $true -or
        $result.staleParentRejected -ne $true -or $result.windowProof.proofVerified -ne $true -or
        $result.windowProof.repeatRejected -ne $true) {
        throw 'DECAM_SCM_QUAL_RESULT'
    }
} catch {
    $failure = $_.Exception.Message
} finally {
    if ($created) {
        try {
            $handle = Get-Service -Name $service
            try {
                if ($handle.Status -ne 'Stopped') { Stop-Service -Name $service }
                $handle.WaitForStatus('Stopped', [TimeSpan]::FromSeconds(10))
            } finally { $handle.Dispose() }
            $null = & $sc delete $service
            if ($LASTEXITCODE -ne 0) { throw 'DECAM_SCM_QUAL_DELETE' }
            $cleaned = $true
        } catch { $failure = ($failure + ' ' + $_.Exception.Message).Trim() }
    }
    $report = [ordered]@{
        schema='BKL046_DECAM_SCM_MANDATE_PIPE_V1'
        verified=($null -eq $failure -and $cleaned)
        nonce=$Nonce
        evidence=$result
        failure=$failure
        temporaryServiceRemoved=$cleaned
        productionTouched=$false
        pixInsightStarted=$false
    }
    [IO.File]::WriteAllText((Join-Path $base 'riscontro.json'), ($report | ConvertTo-Json -Depth 5))
}
if ($null -ne $failure) { throw $failure }
