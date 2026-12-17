using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public static class DsgZtfReplicaObject {
    [StructLayout(LayoutKind.Sequential)]
    struct Information {
        public uint Attributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME Creation, Access, Write;
        public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
    }

    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern SafeFileHandle CreateFile(string path,uint access,uint share,IntPtr security,uint disposition,uint flags,IntPtr template);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool GetFileInformationByHandle(SafeFileHandle file,out Information info);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool SetFileInformationByHandle(SafeFileHandle file,int kind,ref int enabled,uint size);

    static SafeFileHandle Open(string path,bool deletion) {
        const uint Attributes=0x80, Delete=0x10000, OpenExisting=3, ShareReadWrite=3;
        const uint BackupSemantics=0x02000000, OpenReparsePoint=0x00200000;
        SafeFileHandle file=CreateFile(path,Attributes|(deletion?Delete:0),ShareReadWrite,IntPtr.Zero,
            OpenExisting,BackupSemantics|OpenReparsePoint,IntPtr.Zero);
        if(file.IsInvalid) {
            var error=new Win32Exception(Marshal.GetLastWin32Error());
            file.Dispose();
            throw error;
        }
        return file;
    }

    static string ReadIdentity(SafeFileHandle file,bool directory) {
        Information info;
        if(!GetFileInformationByHandle(file,out info)) throw new Win32Exception(Marshal.GetLastWin32Error());
        if((info.Attributes&0x400)!=0||((info.Attributes&0x10)!=0)!=directory||
            (!directory&&info.Links!=1)) throw new InvalidOperationException("ZTF_OBJECT_TYPE");
        return String.Format("{0:X8}:{1:X8}{2:X8}:{3:X8}{4:X8}",info.Volume,info.IndexHigh,info.IndexLow,
            unchecked((uint)info.Creation.dwHighDateTime),unchecked((uint)info.Creation.dwLowDateTime));
    }

    public static string Inspect(string path,bool directory) {
        using(var file=Open(path,false)) return ReadIdentity(file,directory);
    }

    public static void Remove(string path,bool directory,string expected) {
        using(var file=Open(path,true)) {
            if(ReadIdentity(file,directory)!=expected) throw new InvalidOperationException("ZTF_OBJECT_IDENTITY");
            int enabled=1;
            if(!SetFileInformationByHandle(file,4,ref enabled,4)) throw new Win32Exception(Marshal.GetLastWin32Error());
        }
    }
}
