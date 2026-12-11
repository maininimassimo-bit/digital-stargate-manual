using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DsgZtfSondaLabScm {
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenSCManager(string host,string database,uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CreateService(IntPtr scm,string name,string display,uint access,uint type,uint start,uint error,
      string command,string group,IntPtr tag,string dependencies,string account,string password);
    [DllImport("advapi32.dll")] static extern bool CloseServiceHandle(IntPtr handle);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenService(IntPtr scm,string name,uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool StartService(IntPtr service,uint argc,IntPtr argv);
    public static int Start(string name) {
        IntPtr scm=OpenSCManager(null,null,1);
        if(scm==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=OpenService(scm,name,0x10);
            if(service==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
            try { return StartService(service,0,IntPtr.Zero) ? 0 : Marshal.GetLastWin32Error(); }
            finally { CloseServiceHandle(service); }
        } finally { CloseServiceHandle(scm); }
    }
    public static void Register(string name,string command,string account) {
        IntPtr scm=OpenSCManager(null,null,3);
        if(scm==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=CreateService(scm,name,name,1,16,4,1,command,null,IntPtr.Zero,null,account,null);
            if(service==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
            CloseServiceHandle(service);
        } finally { CloseServiceHandle(scm); }
    }
}
