$ErrorActionPreference='Stop'
if([Environment]::MachineName -ine 'DSG-SHARED'){throw 'PJSR_CUSTODY_HOST'}
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=[Security.Principal.WindowsPrincipal]::new($id)
if($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'PJSR_CUSTODY_ORDINARY_TOKEN_REQUIRED'}
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class DsgClaimAccessProbe {
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern SafeFileHandle CreateFileW(string path,uint access,uint share,IntPtr security,uint disposition,uint flags,IntPtr template);
    public static int Open(string path,uint access) {
        using (SafeFileHandle handle=CreateFileW(path,access,7,IntPtr.Zero,3,0x02200000,IntPtr.Zero)) {
            return handle.IsInvalid ? Marshal.GetLastWin32Error() : 0;
        }
    }
}
"@
$path='C:\Program Files\DSG-MARS-UI-control-v11'
$checks=[ordered]@{READ_CONTROL=0x20000;ADD_FILE=2;DELETE_CHILD=0x40;DELETE=0x10000;
    WRITE_DAC=0x40000;WRITE_OWNER=0x80000}
$observed=[ordered]@{}
foreach($key in $checks.Keys){$observed[$key]=[DsgClaimAccessProbe]::Open($path,[uint32]$checks[$key])}
if($observed['READ_CONTROL'] -ne 0 -or @($observed.Keys|Where-Object {$_ -ne 'READ_CONTROL' -and $observed[$_] -ne 5}).Count){
    throw 'PJSR_CUSTODY_UNEXPECTED_EFFECTIVE_ACCESS'
}
[ordered]@{host=[Environment]::MachineName;ordinaryToken=$true;existingProtectedControl=$true;
    openExistingResults=$observed;objectsModified=0} | ConvertTo-Json -Compress
