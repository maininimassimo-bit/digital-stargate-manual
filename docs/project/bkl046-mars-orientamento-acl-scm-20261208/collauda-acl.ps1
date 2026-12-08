& {
    $ErrorActionPreference = 'Stop'
    . (Join-Path $PSScriptRoot 'verifica-acl.ps1')
    if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'ZTF_ACL_HOST' }
    $token = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($token)
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'ZTF_ACL_REQUIRE_ORDINARY_TOKEN'
    }
    $controller = (& "$env:SystemRoot\System32\whoami.exe" /logonid | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $controller -notmatch '^S-1-5-5-[0-9]+-[0-9]+$') {
        throw 'ZTF_ACL_LOGON_SID'
    }
    $sidBytes = [Security.Cryptography.SHA1]::Create().ComputeHash(
        [Text.Encoding]::Unicode.GetBytes('DSGMARSV13OPERATOR'))
    $parts = for ($offset=0; $offset -lt 20; $offset+=4) { [BitConverter]::ToUInt32($sidBytes,$offset) }
    $service = 'S-1-5-80-' + ($parts -join '-')

    $scratch = Join-Path 'O:\' ('ZTF-SCM-ACL-' + [guid]::NewGuid().ToString('N'))
    $null = [IO.Directory]::CreateDirectory($scratch)
    function New-Area([string]$Base,[string]$Role,[string]$Extra) {
        $path = Join-Path $Base $Role
        $dir = [IO.Directory]::CreateDirectory($path)
        $acl = [Security.AccessControl.DirectorySecurity]::new()
        $sddl = (Get-OrientationAclSpec -Role $Role -ControllerSid $controller -ServiceSid $service) + $Extra
        $acl.SetSecurityDescriptorSddlForm($sddl,[Security.AccessControl.AccessControlSections]::Access)
        [IO.FileSystemAclExtensions]::SetAccessControl($dir,$acl)
        return $path
    }

    $pending = New-Area $scratch 'pending' ''
    $consumed = New-Area $scratch 'consumed' ''
    $checkedPending = Assert-OrientationAcl -Path $pending -Role pending -ControllerSid $controller -ServiceSid $service -Replica
    $checkedConsumed = Assert-OrientationAcl -Path $consumed -Role consumed -ControllerSid $controller -ServiceSid $service -Replica
    $request = Join-Path $pending 'request.json'
    $bytes = [Text.Encoding]::ASCII.GetBytes('{"fixture":true}')
    $stream = [IO.File]::Open($request,'CreateNew','Write','None')
    try {
        $stream.Write($bytes,0,$bytes.Length)
        $stream.Flush($true)
    } finally { $stream.Dispose() }
    if ([IO.File]::ReadAllText($request) -cne '{"fixture":true}') { throw 'ZTF_ACL_PENDING_WRITE' }

    if (-not ('ZtfAclRightsProbeV1' -as [type])) {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class ZtfAclRightsProbeV1 {
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern SafeFileHandle CreateFileW(
        string path, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
    public static int Check(string path, uint access) {
        using (var handle = CreateFileW(path, access, 7, IntPtr.Zero, 3, 0x02000000, IntPtr.Zero)) {
            return handle.IsInvalid ? Marshal.GetLastWin32Error() : 0;
        }
    }
}
"@
    }
    foreach ($path in $request,$pending,$consumed) {
        if ([ZtfAclRightsProbeV1]::Check($path,0x40000) -ne 5) { throw 'ZTF_ACL_WRITE_DAC_AVAILABLE' }
    }

    $refused = $false
    try {
        $stream = [IO.File]::Open((Join-Path $consumed 'attempt.json'),'CreateNew','Write','None')
        $stream.Dispose()
    } catch {
        if ($_.Exception.GetBaseException() -isnot [UnauthorizedAccessException]) { throw }
        $refused = $true
    }
    if (!$refused) { throw 'ZTF_ACL_CONTROLLER_CAN_WRITE_CONSUMED' }

    $wrongBase = Join-Path $scratch 'negative'
    $null = [IO.Directory]::CreateDirectory($wrongBase)
    $wrong = New-Area $wrongBase 'consumed' "(A;OICI;0x1201bf;;;$controller)"
    $extraRefused = $false
    try {
        $null = Assert-OrientationAcl -Path $wrong -Role consumed -ControllerSid $controller -ServiceSid $service -Replica
    } catch {
        if ($_.Exception.Message -cne 'ZTF_ACL_DACL') { throw }
        $extraRefused = $true
    }
    if (!$extraRefused) { throw 'ZTF_ACL_EXTRA_ACE_ACCEPTED' }

    [ordered]@{
        computer = $env:COMPUTERNAME
        replica = $scratch
        pending = $checkedPending
        consumed = $checkedConsumed
        ordinaryTokenWrittenAndReadPending = $true
        ordinaryTokenWriteToConsumedDenied = $refused
        consumedControllerAceRefused = $extraRefused
        ordinaryWriteDacDenied = $true
        restrictedServiceTokenTested = $false
        canonicalDirectoriesChanged = $false
        pixInsightStarted = $false
    } | ConvertTo-Json -Depth 4
}
