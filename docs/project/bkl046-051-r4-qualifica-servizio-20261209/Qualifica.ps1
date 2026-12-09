param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{32}$')][string]$Nonce,
    [Parameter(Mandatory=$true)][string]$PackageRoot
)
$ErrorActionPreference = 'Stop'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($id)
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    -not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Contesto amministrativo DSG-Shared richiesto.'
}
$source = Join-Path (Resolve-Path -LiteralPath $PackageRoot).Path 'testimone.py'
$sourcePin = 'DD7145C649EE97F733FE2E6A2D10FDEAB840929C8F00904665F7DFEFAD087212'
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$scm = 'C:\Program Files\DSG-MARS-v12-Signer\service_scm.py'
$expected = @{
    $source = $sourcePin
    $python = 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
    $scm = '853655965770C2C0FF58975BB31226D3B1488F8A89C1649AE793FF4A5B823332'
}
foreach ($file in $expected.Keys) {
    if ((Get-FileHash -LiteralPath $file).Hash -ine $expected[$file]) { throw 'Impronta del pacchetto difforme.' }
}
$service = 'DSGR4Qual' + $Nonce
$account = 'NT SERVICE\' + $service
$base = Join-Path $env:ProgramData ('DSG-R4-Policy-Qualification-' + $Nonce)
$registryBase = 'HKLM:\SOFTWARE\DSG-R4-Policy-Qualification'
$registry = Join-Path $registryBase $Nonce
$publisher = Join-Path $registry 'Publisher'
$sibling = Join-Path $registry 'Sibling'
$testPolicy = 'DSG-R4-QUALIFICATION:' + $Nonce
$sc = Join-Path $env:SystemRoot 'System32\sc.exe'
$icacls = Join-Path $env:SystemRoot 'System32\icacls.exe'
if ((Test-Path -LiteralPath $base) -or (Test-Path -LiteralPath $registry) -or
    (Get-Service -Name $service -ErrorAction SilentlyContinue)) {
    throw 'Identificativo di prova gia presente.'
}
$hasher = [Security.Cryptography.SHA1]::Create()
try { $digest = $hasher.ComputeHash([Text.Encoding]::Unicode.GetBytes($service.ToUpperInvariant())) }
finally { $hasher.Dispose() }
$serviceSid = 'S-1-5-80-' + ((0..4 | ForEach-Object { [BitConverter]::ToUInt32($digest, 4*$_) }) -join '-')

function Protect-Folder([string]$Folder, [string]$ServiceAccess) {
    $rules = @('*S-1-5-18:(OI)(CI)(F)','*S-1-5-32-544:(OI)(CI)(F)',
        ('*'+$serviceSid+':(OI)(CI)('+$ServiceAccess+')'), ('*'+$id.User.Value+':(OI)(CI)(RX)'))
    $null = & $icacls $Folder '/inheritance:r' '/grant:r' @rules
    if ($LASTEXITCODE -ne 0) { throw 'ACL della directory di prova non applicata.' }
}

function Set-ProbeKeyAcl([string]$Key, [bool]$AllowPublisher) {
    $acl = [Security.AccessControl.RegistrySecurity]::new()
    $acl.SetAccessRuleProtection($true, $false)
    foreach ($sid in 'S-1-5-18','S-1-5-32-544','S-1-5-11',$serviceSid) {
        $grantee = [Security.Principal.SecurityIdentifier]::new($sid)
        $access = [Security.AccessControl.RegistryRights]::ReadKey
        if ($sid -in @('S-1-5-18','S-1-5-32-544')) {
            $access = [Security.AccessControl.RegistryRights]::FullControl
        } elseif ($sid -eq $serviceSid -and $AllowPublisher) {
            $access = [Security.AccessControl.RegistryRights]::QueryValues -bor [Security.AccessControl.RegistryRights]::SetValue
        }
        $acl.AddAccessRule([Security.AccessControl.RegistryAccessRule]::new($grantee,$access,'Allow'))
    }
    Set-Acl -LiteralPath $Key -AclObject $acl
}

New-Item -ItemType Directory -Path $base | Out-Null
if ((Get-Item -LiteralPath $base -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'Directory di prova reindirizzata.'
}
Protect-Folder $base RX
$serviceOutput = Join-Path $base 'service'
New-Item -ItemType Directory -Path $serviceOutput | Out-Null
Protect-Folder $serviceOutput M
$worker = Join-Path $base 'testimone.py'
[IO.File]::Copy($source, $worker, $false)
if ((Get-FileHash -LiteralPath $worker).Hash -ine $sourcePin) { throw 'Copia del testimone difforme.' }

Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgR4QualificationService {
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenSCManager(string host, string database, uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CreateService(IntPtr scm, string name, string display, uint access, uint type, uint start, uint error, string command, string group, IntPtr tag, string deps, string account, string password);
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

$created = $false
$evidence = $null
$failure = $null
$registryBaseCreated = $false
$cleanup = @()
try {
    if (!(Test-Path -LiteralPath $registryBase)) {
        New-Item -Path $registryBase | Out-Null
        $registryBaseCreated = $true
    }
    foreach ($key in $registry,$publisher,$sibling) { New-Item -Path $key | Out-Null }
    [void](New-ItemProperty -LiteralPath $publisher -Name RegistryIdentity -Value 'UNINITIALIZED' -PropertyType String)
    [void](New-ItemProperty -LiteralPath $sibling -Name RegistryIdentity -Value 'ISOLATED' -PropertyType String)
    Set-ProbeKeyAcl $registry $false
    Set-ProbeKeyAcl $publisher $true
    Set-ProbeKeyAcl $sibling $false
    $command = '"{0}" -I -S -B "{1}" {2} {3}' -f $python,$worker,$service,$Nonce
    [DsgR4QualificationService]::Register($service,$command,$account)
    $created = $true
    $null = & $sc sidtype $service restricted
    if ($LASTEXITCODE -ne 0) { throw 'Configurazione SID ristretto fallita.' }
    $startResult = & $sc start $service
    $startCode = $LASTEXITCODE
    $witness = Join-Path $serviceOutput 'witness.json'
    $deadline = [DateTime]::UtcNow.AddSeconds(25)
    while (!(Test-Path -LiteralPath $witness) -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (!(Test-Path -LiteralPath $witness)) {
        throw ('Riscontro del servizio assente. Avvio SCM {0}. {1}' -f $startCode,($startResult -join ' '))
    }
    (Get-Service -Name $service).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(10))
    $evidence = Get-Content -LiteralPath $witness -Raw | ConvertFrom-Json
    if ($evidence.session -ne 0 -or $evidence.restricted -ne $true -or $evidence.serviceSidVerified -ne $true -or
        $evidence.policyWritten -ne $true -or $evidence.policyReadBack -ne $true -or
        $evidence.createSubkeyDenied -ne 5 -or $evidence.writeDaclDenied -ne 5 -or $evidence.siblingWriteDenied -ne 5 -or
        (Get-ItemPropertyValue -LiteralPath $publisher -Name RegistryIdentity) -cne $testPolicy -or
        (Get-ItemPropertyValue -LiteralPath $sibling -Name RegistryIdentity) -cne 'ISOLATED') {
        throw 'Riscontro del servizio difforme.'
    }
} catch {
    $failure = $_.Exception.Message
} finally {
    if ($created) {
        try {
            $handle = Get-Service -Name $service
            if ($handle.Status -ne 'Stopped') { Stop-Service -Name $service }
            $handle.WaitForStatus('Stopped', [TimeSpan]::FromSeconds(10))
            $handle.Dispose()
            $null = & $sc delete $service
            if ($LASTEXITCODE -ne 0) { throw 'Rimozione servizio fallita.' }
        } catch { $cleanup += $_.Exception.Message }
    }
    foreach ($key in $publisher,$sibling,$registry) {
        try { if (Test-Path -LiteralPath $key) { Remove-Item -LiteralPath $key } }
        catch { $cleanup += $_.Exception.Message }
    }
    if ($registryBaseCreated) {
        try {
            if (@(Get-ChildItem -LiteralPath $registryBase).Count -eq 0) {
                Remove-Item -LiteralPath $registryBase
            }
        } catch { $cleanup += $_.Exception.Message }
    }
    [ordered]@{
        schema='DSG_R4_SCM_POLICY_QUALIFICATION_V1'
        host=$env:COMPUTERNAME
        nonce=$Nonce
        verified=($null -eq $failure -and $cleanup.Count -eq 0)
        evidence=$evidence
        failure=$failure
        cleanupErrors=$cleanup
        productionTouched=$false
        pixInsightStarted=$false
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $base 'riscontro.json') -Encoding UTF8
}
