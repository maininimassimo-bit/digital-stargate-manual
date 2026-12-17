$ErrorActionPreference = 'Stop'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($id)
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    $id.Name -ine 'DSG-SHARED\DSGSetup' -or
    $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Eseguire su DSG-Shared come DSGSetup con token ordinario.'
}

if (-not ('DsgNtfsBoundaryProbeV1' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public static class DsgNtfsBoundaryProbeV1 {
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFileW(
        string path, uint access, uint share, IntPtr security,
        uint disposition, uint flags, IntPtr template);

    public static int Check(string path, uint access) {
        using (var handle = CreateFileW(path, access, 7, IntPtr.Zero,
                                        3, 0x02200000, IntPtr.Zero)) {
            return handle.IsInvalid ? Marshal.GetLastWin32Error() : 0;
        }
    }
}
'@
}

$root = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$archive = 'O:\dsg-shared-r4-permanent-v3'
$nodes = [ordered]@{
    volumeK = 'K:\'
    project = Split-Path -Parent $root
    coordinator = $root
    state = Join-Path $root 'state'
    hostLock = Join-Path $root 'state\host.lock'
    current = Join-Path $root 'CURRENT.json'
    volumeO = 'O:\'
    archive = $archive
}

function Read-Boundary {
    $report = [ordered]@{}
    foreach ($entry in $nodes.GetEnumerator()) {
        $leaf = Get-Item -LiteralPath $entry.Value -Force
        if ($leaf.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Punto di reparse inatteso: $($entry.Key)"
        }
        $acl = Get-Acl -LiteralPath $leaf.FullName
        $rules = $acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])
        $inheritedModify = @($rules | Where-Object {
            $_.IsInherited -and $_.IdentityReference.Value -eq 'S-1-5-11' -and
            $_.AccessControlType -eq 'Allow' -and
            ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::Modify) -eq
                [Security.AccessControl.FileSystemRights]::Modify
        }).Count -gt 0
        $rights = [ordered]@{ readControl = 0x20000; writeDacl = 0x40000; writeOwner = 0x80000; deleteSelf = 0x10000 }
        if ($leaf.PSIsContainer) {
            $rights.addFile = 0x2
            $rights.addDirectory = 0x4
            $rights.deleteChild = 0x40
        } else {
            $rights.writeData = 0x2
            $rights.writeAttributes = 0x100
        }
        $codes = [ordered]@{}
        foreach ($requested in $rights.GetEnumerator()) {
            $code = [DsgNtfsBoundaryProbeV1]::Check($leaf.FullName, $requested.Value)
            if ($code -notin 0, 5) { throw "Esito non classificato: $($entry.Key) / $($requested.Key) / $code" }
            $codes[$requested.Key] = $code
        }
        $report[$entry.Key] = [ordered]@{
            protectedDacl = $acl.AreAccessRulesProtected
            ownerIsOperator = $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -eq $id.User.Value
            inheritedAuthenticatedUsersModify = $inheritedModify
            readOnlyAttribute = [bool]($leaf.Attributes -band [IO.FileAttributes]::ReadOnly)
            accessWin32 = $codes
        }
    }
    return $report
}

$historical = 'DA446F4272522FD192F6DE3DAB61FB63B22A0F4F8491772AE4475CA0CB2518DD'
$beforeHash = (Get-FileHash -LiteralPath $nodes.current).Hash
if ($beforeHash -cne $historical) { throw 'CURRENT.json storico diverso.' }
$before = Read-Boundary
$after = Read-Boundary
if (($before | ConvertTo-Json -Depth 8 -Compress) -cne ($after | ConvertTo-Json -Depth 8 -Compress) -or
    (Get-FileHash -LiteralPath $nodes.current).Hash -cne $beforeHash) {
    throw 'Il riscontro dei permessi e mutato durante il controllo.'
}
[ordered]@{
    protocol = 'DSG_R4_CANONICAL_NTFS_BOUNDARY_V1'
    host = $env:COMPUTERNAME
    historicalCurrentSha256 = $beforeHash.ToLowerInvariant()
    ordinaryToken = $true
    accessProbeOnly = $true
    serviceTokenObserved = $false
    nodes = $after
    authorizesDeployment = $false
    admissionRequested = $false
} | ConvertTo-Json -Depth 8
