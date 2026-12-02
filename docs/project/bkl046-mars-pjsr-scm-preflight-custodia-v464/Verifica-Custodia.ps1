# Functions for the outer PowerShell caller. Merely loading this file does not run SCM.
function Initialize-MarsInputHandles {
    if ('DsgMarsInput464' -as [type]) {return}
    Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public static class DsgMarsInput464 {
    [StructLayout(LayoutKind.Sequential)]
    private struct Information {
        public uint Attributes; public System.Runtime.InteropServices.ComTypes.FILETIME Created;
        public System.Runtime.InteropServices.ComTypes.FILETIME Accessed;
        public System.Runtime.InteropServices.ComTypes.FILETIME Written;
        public uint Volume; public uint SizeHigh; public uint SizeLow; public uint Links;
        public uint IndexHigh; public uint IndexLow;
    }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    private static extern SafeFileHandle CreateFileW(string path, uint access, uint share,
        IntPtr attributes, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError=true)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle h, out Information info);
    [DllImport("advapi32.dll")]
    private static extern uint GetSecurityInfo(SafeFileHandle h, int type, uint requested,
        IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl, out IntPtr descriptor);
    [DllImport("advapi32.dll")]
    private static extern uint GetSecurityDescriptorLength(IntPtr descriptor);
    [DllImport("kernel32.dll")]
    private static extern IntPtr LocalFree(IntPtr pointer);

    public static SafeFileHandle Open(string path, bool directory, bool metadataOnly) {
        uint flags = 0x00200000u | (directory ? 0x02000000u : 0u);
        uint access = directory ? 0x00020081u : (metadataOnly ? 0x00020080u : 0x80000000u);
        var h = CreateFileW(path, access, directory || metadataOnly ? 3u : 1u,
                            IntPtr.Zero, 3u, flags, IntPtr.Zero);
        if (h.IsInvalid) {
            var error = Marshal.GetLastWin32Error();
            h.Dispose();
            throw new System.ComponentModel.Win32Exception(error);
        }
        try { Identity(h,directory); return h; }
        catch { h.Dispose(); throw; }
    }

    public static string Identity(SafeFileHandle h, bool directory) {
        Information i;
        if (!GetFileInformationByHandle(h,out i))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        if ((i.Attributes & 0x400u) != 0 || (((i.Attributes & 0x10u) != 0) != directory)
            || (!directory && i.Links != 1))
            throw new InvalidDataException("MARS_INPUT_OBJECT_KIND");
        return i.Volume.ToString("X8") + ":" + i.IndexHigh.ToString("X8") + i.IndexLow.ToString("X8")
            + ":" + ((uint)i.Created.dwHighDateTime).ToString("X8") + ((uint)i.Created.dwLowDateTime).ToString("X8");
    }

    public static byte[] Security(SafeFileHandle h) {
        IntPtr descriptor;
        uint rc = GetSecurityInfo(h,1,5,IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,out descriptor);
        if (rc != 0) throw new System.ComponentModel.Win32Exception((int)rc);
        try {
            var size = GetSecurityDescriptorLength(descriptor);
            if (size == 0 || size > 65536) throw new InvalidDataException("MARS_INPUT_ACL_SIZE");
            var buffer = new byte[size];
            Marshal.Copy(descriptor,buffer,0,(int)size);
            return buffer;
        } finally { LocalFree(descriptor); }
    }

    public static FileStream OpenData(string path) {
        var handle = Open(path,false,false);
        try { return new FileStream(handle,FileAccess.Read,4096,false); }
        catch { handle.Dispose(); throw; }
    }
}
'@
}

function Assert-MarsInputAcl($Handle,[bool]$Directory,[string]$Owner) {
    $id=[DsgMarsInput464]::Identity($Handle,$Directory)
    $raw=[Security.AccessControl.RawSecurityDescriptor]::new([DsgMarsInput464]::Security($Handle),0)
    $flags=if ($Directory) {3} else {0}
    $expected=@($Owner,'S-1-5-18')
    if ($raw.Owner.Value -cne $Owner -or
        -not ($raw.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclProtected) -or
        $null -eq $raw.DiscretionaryAcl -or $raw.DiscretionaryAcl.Count -ne 2) {throw 'MARS_INPUT_ACL'}
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($entry in $raw.DiscretionaryAcl) {
        if ($entry -isnot [Security.AccessControl.CommonAce] -or [int]$entry.AceType -ne 0 -or
            [int]$entry.AceFlags -ne $flags -or $entry.AccessMask -ne 0x1f01ff -or
            $expected -cnotcontains $entry.SecurityIdentifier.Value -or
            !$seen.Add($entry.SecurityIdentifier.Value)) {throw 'MARS_INPUT_ACL'}
    }
    $id
}

function Assert-MarsInputData([IO.FileStream]$Stream,$Entry) {
    if ($Stream.Length -ne $Entry.bytes) {throw 'MARS_INPUT_CONTENT'}
    $Stream.Position=0
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $actual=[BitConverter]::ToString($sha.ComputeHash($Stream)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($actual -cne $Entry.sha256) {throw 'MARS_INPUT_CONTENT'}
}

function Invoke-MarsHandleCustody([string]$Root,$Files,[string]$Owner,[scriptblock]$Action) {
    Initialize-MarsInputHandles
    if ([IO.Path]::GetFullPath($Root) -cne $Root -or $Root -cnotmatch '^[A-Za-z]:\\' -or
        $Owner -cnotmatch '^S-1-(?:[0-9]+-)*[0-9]+$') {throw 'MARS_INPUT_SCOPE'}
    $names=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $Files) {
        if ($entry.name -cnotmatch '^[A-Za-z0-9_][A-Za-z0-9_.-]*[A-Za-z0-9]$' -or
            $entry.sha256 -cnotmatch '^[a-f0-9]{64}$' -or $entry.bytes -le 0 -or $entry.bytes -gt 131072 -or
            !$names.Add($entry.name)) {throw 'MARS_INPUT_MEMBER'}
    }
    if (!$names.Contains('transition.lock')) {throw 'MARS_INPUT_LOCK_REQUIRED'}
    $resources=[Collections.Generic.List[IDisposable]]::new()
    $held=@{}
    try {
        $walk=[Collections.Generic.Stack[string]]::new()
        $parent=[IO.Directory]::GetParent($Root)
        while ($null -ne $parent) { $walk.Push($parent.FullName); $parent=$parent.Parent }
        while ($walk.Count) { $resources.Add([DsgMarsInput464]::Open($walk.Pop(),$true,$false)) }
        $folder=[DsgMarsInput464]::Open($Root,$true,$false)
        $resources.Add($folder)
        $rootId=Assert-MarsInputAcl $folder $true $Owner
        $actual=@(Get-ChildItem -LiteralPath $Root -Force | Select-Object -ExpandProperty Name)
        if ($actual.Count -ne $names.Count -or @($actual|Where-Object { !$names.Contains($_) }).Count) {
            throw 'MARS_INPUT_INVENTORY'
        }

        foreach ($entry in $Files) {
            $candidate=Join-Path $Root $entry.name
            $stream=[DsgMarsInput464]::OpenData($candidate)
            $resources.Add($stream)
            $id=Assert-MarsInputAcl $stream.SafeFileHandle $false $Owner
            Assert-MarsInputData $stream $entry
            if ($entry.name -ceq 'transition.lock') {
                $meta=[DsgMarsInput464]::Open($candidate,$false,$true)
                $resources.Add($meta)
                if ((Assert-MarsInputAcl $meta $false $Owner) -cne $id) {throw 'MARS_INPUT_LOCK_IDENTITY'}
                $stream.Dispose()
                $held[$entry.name]=@{handle=$meta;id=$id;entry=$entry}
            } else {
                $held[$entry.name]=@{handle=$stream.SafeFileHandle;id=$id;entry=$entry;stream=$stream}
            }
        }

        $answer=& $Action
        if ((Assert-MarsInputAcl $folder $true $Owner) -cne $rootId) {throw 'MARS_INPUT_ROOT_DRIFT'}
        foreach ($item in $held.Values) {
            if ((Assert-MarsInputAcl $item.handle $false $Owner) -cne $item.id) {throw 'MARS_INPUT_IDENTITY_DRIFT'}
            if ($item.stream) {
                Assert-MarsInputData $item.stream $item.entry
            } else {
                $read=[DsgMarsInput464]::OpenData((Join-Path $Root $item.entry.name))
                try {
                    if ((Assert-MarsInputAcl $read.SafeFileHandle $false $Owner) -cne $item.id) {
                        throw 'MARS_INPUT_LOCK_IDENTITY'
                    }
                    Assert-MarsInputData $read $item.entry
                } finally { $read.Dispose() }
            }
        }
        $answer
    } finally {
        for ($i=$resources.Count-1; $i -ge 0; $i--) { $resources[$i].Dispose() }
    }
}

function Invoke-MarsProductionCustody($Files,[scriptblock]$Action) {
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    $principal=[Security.Principal.WindowsPrincipal]::new($identity)
    if ([Environment]::MachineName -ine 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop' -or
        !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'MARS_INPUT_PRODUCTION_ADMIN'
    }
    Invoke-MarsHandleCustody 'C:\Program Files\DSG-MARS-PJSR-Transition' $Files 'S-1-5-32-544' $Action
}
