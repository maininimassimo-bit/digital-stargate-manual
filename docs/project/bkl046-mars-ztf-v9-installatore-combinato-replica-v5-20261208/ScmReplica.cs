using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Security.AccessControl;

public static class DsgZtfR3ReplicaScm {
    const uint QueryConfig = 1, ChangeConfig = 2, ReadControl = 0x20000, Unchanged = 0xffffffff;
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct Configuration {
        public uint Type, Start, Error;
        [MarshalAs(UnmanagedType.LPWStr)] public string Binary, Group;
        public uint Tag;
        [MarshalAs(UnmanagedType.LPWStr)] public string Dependencies, Account, Display;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct FailureActions {
        public uint Reset;
        public IntPtr RebootMessage, Command;
        public uint Count;
        public IntPtr Actions;
    }
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenSCManager(string host,string database,uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr OpenService(IntPtr scm,string name,uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool QueryServiceConfig(IntPtr service,IntPtr data,uint size,out uint needed);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool QueryServiceConfig2(IntPtr service,uint kind,IntPtr data,uint size,out uint needed);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool ChangeServiceConfig(IntPtr service,uint type,uint start,uint error,
        string binary,string group,IntPtr tag,string dependencies,string user,string password,string display);
    [DllImport("advapi32.dll", SetLastError=true)]
    static extern bool QueryServiceObjectSecurity(IntPtr service,uint kind,byte[] buffer,uint size,out uint needed);
    [DllImport("advapi32.dll")] static extern bool CloseServiceHandle(IntPtr handle);

    static T Handle<T>(string name,uint access,Func<IntPtr,T> action) {
        IntPtr scm=OpenSCManager(null,null,1);
        if(scm==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=OpenService(scm,name,access);
            if(service==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
            try { return action(service); } finally { CloseServiceHandle(service); }
        } finally { CloseServiceHandle(scm); }
    }

    static Configuration Expected(IntPtr h,string name,string path) {
        IntPtr data=Marshal.AllocHGlobal(8192);
        try {
            uint needed;
            if(!QueryServiceConfig(h,data,8192,out needed)) throw new Win32Exception(Marshal.GetLastWin32Error());
            var value=(Configuration)Marshal.PtrToStructure(data,typeof(Configuration));
            if(value.Type!=16 || value.Binary!=path || !String.Equals(value.Account,"NT SERVICE\\"+name,StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_CONFIG_DRIFT");
            return value;
        } finally { Marshal.FreeHGlobal(data); }
    }

    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CreateService(IntPtr scm,string name,string display,uint access,uint type,uint start,uint error,
        string command,string group,IntPtr tag,string dependencies,string account,string password);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool StartService(IntPtr service,uint argc,IntPtr argv);

    public static void Register(string name,string command) {
        IntPtr scm=OpenSCManager(null,null,3);
        if(scm==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=CreateService(scm,name,name,1,16,4,1,command,null,IntPtr.Zero,null,"NT SERVICE\\"+name,null);
            if(service==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
            CloseServiceHandle(service);
        } finally { CloseServiceHandle(scm); }
    }

    public static void SetPhase(string name,string previous,string next,uint start) {
        Handle(name,QueryConfig|ChangeConfig, delegate(IntPtr h) {
            if(Expected(h,name,previous).Start!=4) throw new InvalidOperationException("ZTF_INSTALL_NOT_DISABLED");
            if(!ChangeServiceConfig(h,Unchanged,start,Unchanged,next,null,IntPtr.Zero,null,null,null,null))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            if(Expected(h,name,next).Start!=start) throw new InvalidOperationException("ZTF_INSTALL_PHASE_DRIFT");
            return true;
        });
    }

    public static int Start(string name) {
        return Handle(name,0x10,delegate(IntPtr h) {
            return StartService(h,0,IntPtr.Zero)?0:Marshal.GetLastWin32Error();
        });
    }

    public static void Disable(string name,string path) {
        Handle(name,QueryConfig|ChangeConfig, delegate(IntPtr h) {
            var current=Expected(h,name,path);
            if(current.Start!=4 && !ChangeServiceConfig(h,Unchanged,4,Unchanged,null,null,IntPtr.Zero,null,null,null,null))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            if(Expected(h,name,path).Start!=4) throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_DISABLE");
            return true;
        });
    }

    public static void Verify(string name,string path,string descriptor,uint start) {
        Handle(name,QueryConfig|ReadControl, delegate(IntPtr h) {
            if(Expected(h,name,path).Start!=start) throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_STARTMODE");
            IntPtr data=Marshal.AllocHGlobal(8192);
            try {
                uint needed;
                if(!QueryServiceConfig2(h,5,data,8192,out needed)) throw new Win32Exception(Marshal.GetLastWin32Error());
                if(Marshal.ReadInt32(data)!=3) throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_SIDTYPE");
                if(!QueryServiceConfig2(h,8,data,8192,out needed)) throw new Win32Exception(Marshal.GetLastWin32Error());
                if(Marshal.ReadInt32(data)!=0) throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_TRIGGERS");
                if(!QueryServiceConfig2(h,2,data,8192,out needed)) throw new Win32Exception(Marshal.GetLastWin32Error());
                var failure=(FailureActions)Marshal.PtrToStructure(data,typeof(FailureActions));
                if(failure.Count!=0 || failure.Command!=IntPtr.Zero || failure.RebootMessage!=IntPtr.Zero)
                    throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_FAILURE_ACTIONS");
                byte[] acl=new byte[8192];
                if(!QueryServiceObjectSecurity(h,4,acl,(uint)acl.Length,out needed))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                string actual=new RawSecurityDescriptor(acl,0).GetSddlForm(AccessControlSections.Access);
                string expected=new RawSecurityDescriptor(descriptor).GetSddlForm(AccessControlSections.Access);
                if(actual!=expected) throw new InvalidOperationException("OPERATOR_COMMISSION_NATIVE_DACL");
            } finally { Marshal.FreeHGlobal(data); }
            return true;
        });
    }
}
