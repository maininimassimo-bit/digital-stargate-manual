[CmdletBinding()]
param(
    [ValidateSet('Inspect','Install')][string]$Mode = 'Inspect'
)

$ErrorActionPreference = 'Stop'
$manifestPin = '5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8'
$adminRootName = 'DSG-MARS-PJSR-Transition'
$allowed = @('avvia_sonda.py','ricevuta_osservata.py','preosservazione.py','lega.py','intento.py',
    'custodia_r4.py','acl_bootstrap.py','r4_access.py','ricevuta.py','osserva.py',
    'osserva-servizio.py','verifica-sonda.ps1','transition.lock','osservatore_scm.py')

function Digest([byte[]]$Raw) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($Raw)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Ordinary([string]$Path, [bool]$Directory) {
    $x = Get-Item -LiteralPath $Path -Force
    if ([bool]$x.PSIsContainer -ne $Directory -or ($x.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'PJSR_ADMIN_LAYOUT_OBJECT'
    }
    $x
}

function Load-Bytes([string]$Path, [int]$Limit) {
    $item = Ordinary $Path $false
    $stream = [IO.File]::Open($item.FullName,'Open','Read','Read')
    try {
        if ($stream.Length -lt 1 -or $stream.Length -gt $Limit) {throw 'PJSR_ADMIN_LAYOUT_SIZE'}
        $memory = [IO.MemoryStream]::new()
        try {
            $stream.CopyTo($memory)
            ,$memory.ToArray()
        } finally { $memory.Dispose() }
    } finally { $stream.Dispose() }
}

function Read-Package([string]$Source) {
    $null = Ordinary $Source $true
    $payload = Join-Path $Source 'payload'
    $null = Ordinary $payload $true
    $raw = Load-Bytes (Join-Path $Source 'manifest.json') 32768
    if ((Digest $raw) -cne $manifestPin) {throw 'PJSR_ADMIN_LAYOUT_MANIFEST_PIN'}
    $manifest = [Text.UTF8Encoding]::new($false,$true).GetString($raw) | ConvertFrom-Json
    if ($manifest.schema -cne 'BKL046_MARS_PROBE_ADMIN_LAYOUT_V1' -or
        $manifest.host -cne 'DSG-SHARED' -or $manifest.directory -cne $adminRootName -or
        $manifest.serviceChanges -isnot [bool] -or $manifest.serviceChanges -or
        @($manifest.files).Count -ne $allowed.Count) {throw 'PJSR_ADMIN_LAYOUT_MANIFEST_SCOPE'}
    $bundle = [Collections.Generic.Dictionary[string,byte[]]]::new([StringComparer]::Ordinal)
    foreach ($row in $manifest.files) {
        if ($allowed -cnotcontains $row.name -or $row.sha256 -cnotmatch '^[a-f0-9]{64}$' -or
            $bundle.ContainsKey($row.name)) {throw 'PJSR_ADMIN_LAYOUT_MEMBER'}
        $bytes = Load-Bytes (Join-Path $payload $row.name) 131072
        if ($bytes.Length -ne $row.bytes -or (Digest $bytes) -cne $row.sha256) {throw 'PJSR_ADMIN_LAYOUT_MEMBER_PIN'}
        $bundle.Add($row.name,$bytes)
    }
    if (@(Get-ChildItem -LiteralPath $payload -Force).Count -ne $bundle.Count) {throw 'PJSR_ADMIN_LAYOUT_EXTRA'}
    ,$bundle
}

function Acl-Shape($Security) {
    $raw = [Security.AccessControl.RawSecurityDescriptor]::new($Security.GetSecurityDescriptorBinaryForm(),0)
    if ($null -eq $raw.DiscretionaryAcl) {throw 'PJSR_ADMIN_LAYOUT_NULL_DACL'}
    $entries = @(foreach ($entry in $raw.DiscretionaryAcl) {
        '{0}|{1}|{2}|{3}' -f $entry.SecurityIdentifier.Value,([int]$entry.AceType),([int]$entry.AceFlags),$entry.AccessMask
    })
    '{0}|{1}|{2}' -f $raw.Owner.Value,$Security.AreAccessRulesProtected,((@($entries)|Sort-Object) -join ';')
}

function Assert-Acl([string]$Path, $Expected) {
    if ((Acl-Shape (Get-Acl -LiteralPath $Path)) -cne (Acl-Shape $Expected)) {
        throw 'PJSR_ADMIN_LAYOUT_ACL'
    }
}

function New-DirectoryExclusive([string]$Path, $Acl) {
    if (-not ('DsgMarsDirectory462' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class DsgMarsDirectory462 {
    [StructLayout(LayoutKind.Sequential)]
    private struct Attributes {
        public int Length;
        public IntPtr Descriptor;
        public int Inherit;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool CreateDirectoryW(string path, ref Attributes attrs);
    public static void Create(string path, byte[] descriptor) {
        var buffer = GCHandle.Alloc(descriptor, GCHandleType.Pinned);
        try {
            var attrs = new Attributes { Length = Marshal.SizeOf(typeof(Attributes)),
                Descriptor = buffer.AddrOfPinnedObject(), Inherit = 0 };
            if (!CreateDirectoryW(path, ref attrs))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        } finally { buffer.Free(); }
    }
}
'@
    }
    [DsgMarsDirectory462]::Create($Path,$Acl.GetSecurityDescriptorBinaryForm())
}

function Assert-Tree([string]$Path, $Bundle, $DirectoryAcl, $FileAcl) {
    $null = Ordinary $Path $true
    Assert-Acl $Path $DirectoryAcl
    if (@(Get-ChildItem -LiteralPath $Path -Force).Count -ne $Bundle.Count) {throw 'PJSR_ADMIN_LAYOUT_INVENTORY'}
    foreach ($name in $Bundle.Keys) {
        $leaf = Join-Path $Path $name
        $actual = Load-Bytes $leaf 131072
        if ($actual.Length -ne $Bundle[$name].Length -or (Digest $actual) -cne (Digest $Bundle[$name])) {
            throw 'PJSR_ADMIN_LAYOUT_READBACK'
        }
        Assert-Acl $leaf $FileAcl
    }
}

function Install-Tree([string]$Parent, [string]$Leaf, [string]$Owner, $Bundle) {
    $null = Ordinary $Parent $true
    if ($Leaf -cne $adminRootName -or $Owner -cnotmatch '^S-1-(?:[0-9]+-)*[0-9]+$') {
        throw 'PJSR_ADMIN_LAYOUT_TARGET'
    }
    $target = Join-Path $Parent $Leaf
    if (Get-Item -LiteralPath $target -ErrorAction SilentlyContinue) {throw 'PJSR_ADMIN_LAYOUT_EXISTS'}
    $staging = Join-Path $Parent ($Leaf + '.stage-' + [guid]::NewGuid().ToString('N'))
    $dir = [Security.AccessControl.DirectorySecurity]::new()
    $dir.SetSecurityDescriptorSddlForm("O:${Owner}D:P(A;OICI;FA;;;$Owner)(A;OICI;FA;;;SY)")
    $file = [Security.AccessControl.FileSecurity]::new()
    $file.SetSecurityDescriptorSddlForm("O:${Owner}D:P(A;;FA;;;$Owner)(A;;FA;;;SY)")
    New-DirectoryExclusive $staging $dir
    Assert-Acl $staging $dir
    foreach ($name in $Bundle.Keys) {
        $leafPath = Join-Path $staging $name
        $stream = [IO.FileStream]::new($leafPath,[IO.FileMode]::CreateNew,
            [Security.AccessControl.FileSystemRights]::Write,[IO.FileShare]::None,65536,
            [IO.FileOptions]::WriteThrough,$file)
        try { $stream.Write($Bundle[$name],0,$Bundle[$name].Length); $stream.Flush($true) }
        finally { $stream.Dispose() }
    }
    Assert-Tree $staging $Bundle $dir $file
    [IO.Directory]::Move($staging,$target)
    Assert-Tree $target $Bundle $dir $file
    [ordered]@{mode='Install';target=$target;verifiedFiles=$Bundle.Count;manifestSha256=$manifestPin;
        owner=$Owner;serviceRegistered=$false;serviceStarted=$false;registryWritten=$false}
}

# ENTRY - this block has no SCM dependency.
if ([Environment]::MachineName -ine 'DSG-SHARED') {throw 'PJSR_ADMIN_LAYOUT_HOST'}
$source = 'O:\BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465'
$parent = 'C:\Program Files'
if ($Mode -eq 'Install') {
    $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if ($PSVersionTable.PSEdition -cne 'Desktop' -or
        !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'PJSR_ADMIN_LAYOUT_ELEVATED_DESKTOP'
    }
}
$bundle = Read-Package $source
if ($Mode -eq 'Inspect') {
    [ordered]@{mode=$Mode;verifiedFiles=$bundle.Count;manifestSha256=$manifestPin;
        targetPresent=(Test-Path -LiteralPath (Join-Path $parent $adminRootName));
        serviceRegistered=$false;serviceStarted=$false;registryWritten=$false} | ConvertTo-Json -Compress
    return
}
Install-Tree $parent $adminRootName 'S-1-5-32-544' $bundle | ConvertTo-Json -Compress
