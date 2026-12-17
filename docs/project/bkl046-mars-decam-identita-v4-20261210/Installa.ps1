param(
    [Parameter(Mandatory=$true)][ValidatePattern('^S-1-5-21-(\d+-){3}\d+$')][string]$ObserverSid,
    [Parameter(Mandatory=$true)][string]$PackageRoot
)
$ErrorActionPreference = 'Stop'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($id)
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'DECAM_IDENTITY_ADMIN_REQUIRED'
}

$base = Join-Path $env:ProgramData 'DSG-DECam-V4'
$package = (Resolve-Path -LiteralPath $PackageRoot).Path
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$sc = Join-Path $env:SystemRoot 'System32\sc.exe'
$icacls = Join-Path $env:SystemRoot 'System32\icacls.exe'
$services = [ordered]@{
    arb='DSGDecamV4Arb'
    rq='DSGDecamV4Rq'
    deployment='DSGDecamV4Deployment'
    operator='DSGDecamV4Operator'
}
$sources = [ordered]@{
    'commissiona.py'=@((Join-Path $package 'commissiona.py'),'2C7D80316838ACF0530A3E34A7C47425FDF023EFCF6951B8D43FE9289A454F01')
    'chiave-ruolo.cjs'=@((Join-Path $package 'chiave-ruolo.cjs'),'67177916A3B3953BE73700129167764D298E37ADF4DD9FEA3BA5198A9F8FCC56')
    'chiave.cjs'=@('O:\BKL046-MARS-PJSR-chiave-servizio-v370\chiave.cjs','04D33F601D24E17D3E490D7502C03ACB5E30D6489B31F581BA0439C5342802C5')
    'custodia_dpapi.py'=@('O:\BKL046-MARS-PJSR-chiave-servizio-v370\custodia_dpapi.py','EAAB417A9B3A6D2BD3164D6D7E3236C9CA25DEEB197ED5CBA0C7FA265B77D49F')
}
function Verify-Pin([string]$Path, [string]$Pin) {
    if ((Get-FileHash -LiteralPath $Path).Hash -ine $Pin) { throw ('DECAM_IDENTITY_PIN ' + $Path) }
}
Verify-Pin $python 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
foreach ($source in $sources.Values) { Verify-Pin $source[0] $source[1] }
if (Test-Path -LiteralPath $base) { throw 'DECAM_IDENTITY_BASE_ALREADY_PRESENT' }
foreach ($name in $services.Values) {
    if (Get-Service -Name $name -ErrorAction SilentlyContinue) { throw 'DECAM_IDENTITY_SERVICE_ALREADY_PRESENT' }
}

function Service-Sid([string]$Service) {
    $hasher = [Security.Cryptography.SHA1]::Create()
    try { $digest = $hasher.ComputeHash([Text.Encoding]::Unicode.GetBytes($Service.ToUpperInvariant())) }
    finally { $hasher.Dispose() }
    return 'S-1-5-80-' + ((0..4 | ForEach-Object { [BitConverter]::ToUInt32($digest, 4*$_) }) -join '-')
}
function Protect-Directory([string]$Folder, [string[]]$Rules) {
    $item = Get-Item -LiteralPath $Folder
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'DECAM_IDENTITY_REPARSE' }
    $grants = @('*S-1-5-18:(OI)(CI)(F)', '*S-1-5-32-544:(OI)(CI)(F)') + $Rules
    $output = & $icacls $Folder '/inheritance:r' '/grant:r' @grants 2>&1
    if ($LASTEXITCODE -ne 0) { throw ('DECAM_IDENTITY_ACL ' + ($output -join ' ')) }
}
if (-not ('DsgDecamIdentityService' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgDecamIdentityService {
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
Protect-Directory $base @('*'+$ObserverSid+':(OI)(CI)(RX)')
$code = (New-Item -ItemType Directory -Path (Join-Path $base 'code')).FullName
$vault = (New-Item -ItemType Directory -Path (Join-Path $base 'vault')).FullName
$public = (New-Item -ItemType Directory -Path (Join-Path $base 'public')).FullName
$sids = [ordered]@{}
$initialRoles = @()
$failure = $null
try {
    $launcher = Join-Path $code 'commissiona.py'
    foreach ($role in $services.Keys) {
        $name = $services[$role]
        $command = '"{0}" -I -S -B "{1}" {2} {3}' -f $python,$launcher,$role,$name
        [DsgDecamIdentityService]::Register($name,$command,('NT SERVICE\'+$name))
        $sids[$role] = Service-Sid $name
        $null = & $sc sidtype $name restricted
        if ($LASTEXITCODE -ne 0) {throw ('DECAM_IDENTITY_SIDTYPE ' + $role)}
    }
    $sids['observer'] = $ObserverSid
    $read = @($sids.Values | ForEach-Object { '*'+$_+':(OI)(CI)(RX)' })
    foreach ($folder in $base,$code,$vault,$public) { Protect-Directory $folder $read }
    foreach ($role in $sids.Keys) {
        $privateDirectory = (New-Item -ItemType Directory -Path (Join-Path $vault $role)).FullName
        $publicDirectory = (New-Item -ItemType Directory -Path (Join-Path $public $role)).FullName
        $writer = '*'+$sids[$role]+':(OI)(CI)(M)'
        $readPublic = if ($role -eq 'observer') { @($writer) } else { @($writer,('*'+$ObserverSid+':(OI)(CI)(RX)')) }
        Protect-Directory $privateDirectory @($writer)
        Protect-Directory $publicDirectory $readPublic
    }
    foreach ($leaf in $sources.Keys) {
        $target = Join-Path $code $leaf
        [IO.File]::Copy($sources[$leaf][0],$target,$false)
        Verify-Pin $target $sources[$leaf][1]
    }
    foreach ($role in $services.Keys) {
        $name = $services[$role]
        $started = & $sc start $name
        if ($LASTEXITCODE -ne 0) { throw ($started -join ' ') }
        $handle = Get-Service -Name $name
        try { $handle.WaitForStatus('Stopped',[TimeSpan]::FromSeconds(26)) }
        finally { $handle.Dispose() }
        $receiptPath = Join-Path (Join-Path $public $role) 'key.json'
        if (!(Test-Path -LiteralPath $receiptPath -PathType Leaf)) { throw ('DECAM_IDENTITY_ROLE_NOT_COMMISSIONED ' + $role) }
        $initialRoles += $role
    }
} catch {
    $failure = $_.Exception.Message
} finally {
    $report = [ordered]@{
        schema='BKL046_DECAM_V4_SCM_COMMISSIONING_V1'
        readyForObserver=($null -eq $failure -and $initialRoles.Count -eq 4)
        roleServices=$initialRoles
        failure=$failure
        productionAttested=$false
        admissionRequested=$false
    }
    [IO.File]::WriteAllText((Join-Path $base 'commissioning.json'), ($report | ConvertTo-Json -Depth 4))
}
if ($failure) { throw $failure }
