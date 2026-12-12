function Initialize-MarsPrivilege466 {
    if ('DsgMarsObserverToken466' -as [type]) {throw 'PJSR_PREFLIGHT_FRESH_SESSION_REQUIRED'}
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgMarsObserverToken466 {
    private const int NoToken = 1008;
    [StructLayout(LayoutKind.Sequential)] private struct Luid { public uint Low; public int High; }
    [StructLayout(LayoutKind.Sequential)] private struct Entry { public Luid Id; public uint Attributes; }
    [StructLayout(LayoutKind.Sequential)] private struct Changes { public uint Count; public Entry Item; }
    [StructLayout(LayoutKind.Sequential)] private struct CheckSet { public uint Count; public uint Control; public Entry Item; }
    [DllImport("kernel32.dll")] private static extern IntPtr GetCurrentThread();
    [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", EntryPoint="SetLastError")] private static extern void ClearLastError(uint error);
    [DllImport("advapi32.dll", SetLastError=true)]
    private static extern bool OpenThreadToken(IntPtr thread,uint rights,bool asSelf,out IntPtr token);
    [DllImport("advapi32.dll", SetLastError=true)] private static extern bool ImpersonateSelf(int level);
    [DllImport("advapi32.dll", SetLastError=true)] private static extern bool RevertToSelf();
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    private static extern bool LookupPrivilegeValueW(string machine,string name,out Luid id);
    [DllImport("advapi32.dll", SetLastError=true)]
    private static extern bool AdjustTokenPrivileges(IntPtr token,bool disableAll,ref Changes changes,
        uint oldLength,IntPtr oldState,IntPtr returned);
    [DllImport("advapi32.dll", SetLastError=true)]
    private static extern bool PrivilegeCheck(IntPtr token,ref CheckSet requested,out bool result);

    private static void Check(bool success) {
        if (!success) throw new Win32Exception(Marshal.GetLastWin32Error());
    }
    public static bool NoThreadToken() {
        IntPtr token;
        if (OpenThreadToken(GetCurrentThread(),8,true,out token)) {
            CloseHandle(token);
            return false;
        }
        int error=Marshal.GetLastWin32Error();
        if (error != NoToken) throw new Win32Exception(error);
        return true;
    }
    public static void Confirm(string name) {
        if (name != "SeDebugPrivilege" && name != "SeChangeNotifyPrivilege")
            throw new InvalidOperationException("PJSR_PREFLIGHT_PRIVILEGE_SCOPE");
        if (!NoThreadToken()) throw new InvalidOperationException("PJSR_PREFLIGHT_ALREADY_IMPERSONATING");
        Luid luid;
        Check(LookupPrivilegeValueW(null,name,out luid));
        Check(ImpersonateSelf(2));
        try {
            IntPtr token;
            Check(OpenThreadToken(GetCurrentThread(),40,true,out token));
            try {
                var changes=new Changes { Count=1, Item=new Entry { Id=luid, Attributes=2 } };
                ClearLastError(0);
                bool adjusted=AdjustTokenPrivileges(token,false,ref changes,0,IntPtr.Zero,IntPtr.Zero);
                int error=Marshal.GetLastWin32Error();
                if (!adjusted || error != 0) throw new Win32Exception(error);
                var check=new CheckSet { Count=1, Control=1, Item=new Entry { Id=luid } };
                bool enabled;
                Check(PrivilegeCheck(token,ref check,out enabled));
                if (!enabled) throw new InvalidOperationException("PJSR_PREFLIGHT_PRIVILEGE_DISABLED");
            } finally { CloseHandle(token); }
        } finally {
            Check(RevertToSelf());
            if (!NoThreadToken()) throw new InvalidOperationException("PJSR_PREFLIGHT_TOKEN_NOT_REVERTED");
        }
    }
}
'@
}
function Confirm-MarsObserverPrivilege466 {
    Initialize-MarsPrivilege466
    [DsgMarsObserverToken466]::Confirm('SeDebugPrivilege')
}
