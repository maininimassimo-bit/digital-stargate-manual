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

$service = 'DSGDecamMaterialQual' + $Nonce
$base = Join-Path $env:ProgramData ('DSG-DECam-Material-SCM-Qualification-' + $Nonce)
$sourceRoot = (Resolve-Path -LiteralPath $PackageRoot).Path
$workspace = Split-Path -Parent $sourceRoot
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$scm = 'C:\Program Files\DSG-MARS-v12-Signer\service_scm.py'
$files = [ordered]@{
    'testimone.py' = @((Join-Path $sourceRoot 'testimone.py'), '157D9B17D281B4CDE1FDE9B9EB6B8BF593B1A3E8BA0F2C64B4617FE413763282')
    'firma-prova.cjs' = @((Join-Path $sourceRoot 'firma-prova.cjs'), '931591D07F57337489B8ABA4CEB7E9213BF0C2D16AAF28E92F21F810C5CB79DD')
    'prepara.py' = @((Join-Path $sourceRoot 'prepara.py'), 'F5DFF3D3C4F9226FE5D1788D2AA16728F93B5B13E2AA346643D74B8C5D46E512')
    'materiale.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Firmatario-V3-20261209\materiale.cjs'), '68780A2B4AF14BA13ADEB6BEA409DAAB6A699807EEA6A4771A53FF2D8B50C5F6')
    'autorita.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210\autorita.cjs'), '2B098D70D5139428BBE214BC4D53593C8C7EB2E450F57F3AE849BE2CAAAF09E0')
    'firmatario.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210\firmatario.cjs'), '99EEDCAD0294A8BABB744C50A18ECBC6FC294BE3886D53B2A8D6A1F179644147')
    'custodia.cjs' = @((Join-Path $workspace 'BKL046-MARS-DECam-Firmatario-V3-20261209\custodia.cjs'), '050EBDF1B115CFC3D5EF1902275DF3CD8FAD53DAEC0F9D2DC5968E1975E671A6')
    'chiave.cjs' = @('O:\BKL046-MARS-PJSR-chiave-servizio-v370\chiave.cjs', '04D33F601D24E17D3E490D7502C03ACB5E30D6489B31F581BA0439C5342802C5')
    'custodia_dpapi.py' = @('O:\BKL046-MARS-PJSR-chiave-servizio-v370\custodia_dpapi.py', 'EAAB417A9B3A6D2BD3164D6D7E3236C9CA25DEEB197ED5CBA0C7FA265B77D49F')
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

if (-not ('DsgDecamMaterialQualificationService' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgDecamMaterialQualificationService {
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
    [DsgDecamMaterialQualificationService]::Register($service,$command,('NT SERVICE\'+$service))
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
    $deadline = [DateTime]::UtcNow.AddSeconds(55)
    while (!(Test-Path -LiteralPath $status) -and !(Test-Path -LiteralPath $errorFile) -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (Test-Path -LiteralPath $errorFile) { throw (Get-Content -LiteralPath $errorFile -Raw) }
    $result = Get-Content -LiteralPath $status -Raw | ConvertFrom-Json
    if ($result.session -ne 0 -or $result.restricted -ne $true -or $result.serviceSidVerified -ne $true -or
        $result.observerSession -le 0 -or $result.kernelPeerPidVerified -ne $true -or $result.responseVerified -ne $true -or
        $result.scope -cne 'SCM_LIVE_R4_PREPARED_SIGNED' -or $result.sameReadback -ne $true -or
        $result.liveReservationObservedTwice -ne $true -or $result.wrongCallerFiletimeRejected -ne $true -or
        $result.staleParentRejected -ne $true -or $result.signing.actualReplicaReadbacks -lt 8 -or
        $result.signing.actualDpapiCurrentUser -ne $true -or $result.signing.signatureCount -ne 2 -or
        $result.signing.materialReadbacks -ne 4 -or $result.signing.preparedMaterialPinMismatchRejected -ne $true) {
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
        schema='BKL046_DECAM_SCM_LIVE_MATERIAL_SIGNED_V1'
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
