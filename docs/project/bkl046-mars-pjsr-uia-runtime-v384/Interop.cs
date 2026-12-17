using System;
using System.Runtime.InteropServices;
using System.Text;
public static class DsgTerminalUia {
    private delegate bool Visitor(IntPtr hwnd, IntPtr context);
    [DllImport("user32.dll",SetLastError=true)] private static extern bool EnumWindows(Visitor visitor,IntPtr context);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr hwnd,uint flag);
    [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr hwnd,uint flag);
    [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hwnd,StringBuilder name,int limit);
    public static int OtherVisible(uint pid,IntPtr main) {
        int count=0;
        Visitor callback=delegate(IntPtr hwnd,IntPtr context) {
            uint owner;
            if(hwnd!=main && IsWindowVisible(hwnd) && GetWindowThreadProcessId(hwnd,out owner)!=0 && owner==pid)
                ++count;
            return true;
        };
        if(!EnumWindows(callback,IntPtr.Zero)) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        return count;
    }
}
