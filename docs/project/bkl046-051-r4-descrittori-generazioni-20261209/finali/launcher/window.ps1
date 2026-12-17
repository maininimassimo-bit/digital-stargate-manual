param([string]$Ticket,[ValidateSet('Identify','Capture','Close')][string]$Mode,[string]$Png)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class DsgQtWindow {
    [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr hwnd, uint flag);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr hwnd);
    private delegate bool WindowVisitor(IntPtr hwnd, IntPtr param);
    [DllImport("user32.dll",SetLastError=true)] private static extern bool EnumWindows(WindowVisitor visitor, IntPtr param);
    public static bool OnlyVisible(uint expected, IntPtr hwnd) {
        int count = 0;
        bool seen = false;
        WindowVisitor visitor = delegate(IntPtr candidate, IntPtr p) {
            uint pid;
            if (IsWindowVisible(candidate) && GetWindowThreadProcessId(candidate,out pid)!=0 && pid==expected) {
                ++count;
                if (candidate == hwnd) seen = true;
            }
            return true;
        };
        return EnumWindows(visitor,IntPtr.Zero) && count == 1 && seen;
    }
    public static IntPtr UniqueVisible(uint expected) {
        IntPtr found = IntPtr.Zero;
        int count = 0;
        WindowVisitor visitor = delegate(IntPtr candidate, IntPtr param) {
            uint pid;
            if (IsWindowVisible(candidate) && GetWindowThreadProcessId(candidate,out pid)!=0 && pid==expected) {
                ++count;
                found = candidate;
            }
            return true;
        };
        return EnumWindows(visitor,IntPtr.Zero) && count == 1 ? found : IntPtr.Zero;
    }
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hwnd, StringBuilder text, int length);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out Rect rect);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int length);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr dc, uint flags);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll",SetLastError=true)] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll", SetLastError=true)] public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wparam, IntPtr lparam);
}
"@
if ([DsgQtWindow]::SetThreadDpiAwarenessContext([IntPtr](-4)) -eq [IntPtr]::Zero) {
    throw 'QT_WINDOW_DPI_CONTEXT'
}
$id = [Console]::In.ReadToEnd() | ConvertFrom-Json
$registry = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$expectedImage = 'C:\Program Files\PixInsight\bin\PixInsight.exe'
$expectedImageSha256 = '76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'
$expectedTitle = 'PixInsight'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    $id.pid -le 0 -or $id.parentPid -le 0 -or $id.callerPid -le 0 -or $id.guardianPid -le 0) {
    throw 'F06_WINDOW_CONTEXT'
}
$proc = Get-Process -Id $id.pid
$nativeHandle = $proc.Handle
$hwnd = if ($Mode -eq 'Identify') {
    [DsgQtWindow]::UniqueVisible([uint32]$proc.Id)
} else {
    [IntPtr]([Int64]$id.hwnd)
}
if ($hwnd -eq [IntPtr]::Zero) {throw 'F06_WINDOW_NO_UNIQUE_TARGET'}
$readerSession = (Get-Process -Id $PID).SessionId
function Assert-Window {
    $proc.Refresh()
    $owner = [uint32]0
    $title = [Text.StringBuilder]::new(200)
    $null = [DsgQtWindow]::GetWindowText($hwnd,$title,$title.Capacity)
    if ($proc.HasExited -or $readerSession -le 0 -or $proc.SessionId -ne $readerSession -or
        $proc.SessionId -ne $id.session -or
        $proc.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $id.creationFiletime -or
        [DsgQtWindow]::GetWindowThreadProcessId($hwnd,[ref]$owner) -eq 0 -or $owner -ne $proc.Id -or
        [DsgQtWindow]::GetAncestor($hwnd,2) -ne $hwnd -or
        ![DsgQtWindow]::IsWindowVisible($hwnd) -or $title.ToString() -cne $expectedTitle) {
        throw 'QT_WINDOW_IDENTITY'
    }
    $class = [Text.StringBuilder]::new(256)
    if ([DsgQtWindow]::GetClassName($hwnd,$class,$class.Capacity) -le 0 -or
        ($Mode -ne 'Identify' -and $id.windowClass -cne $class.ToString())) {
        throw 'F06_WINDOW_CLASS'
    }
    $script:observedClass = $class.ToString()
}
function Get-Digest([string]$Path) {
    $sha=[Security.Cryptography.SHA256]::Create()
    $stream=[IO.File]::OpenRead($Path)
    try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
    finally { $stream.Dispose(); $sha.Dispose() }
}
function Assert-Reservation {
    $reservation = [guid]::ParseExact($id.reservation,'D').ToString()
    if ($reservation -cne $id.reservation -or $id.operation -cne '05664aa9514d4debb235d72284e00693' -or
        $id.request -cnotmatch '^[a-f0-9]{64}$' -or $id.acquiredSha256 -cnotmatch '^[a-f0-9]{64}$' -or $id.originalSha256 -cnotmatch '^[a-f0-9]{64}$') {
        throw 'MARS_WINDOW_SCOPE'
    }
    $pinned = [ordered]@{
        'active.json' = $id.acquiredSha256
        "$reservation-acquired.json" = $id.acquiredSha256
        "$reservation-original.json" = $id.originalSha256
    }
    foreach ($name in $pinned.Keys) {
        $p = Join-Path $registry $name
        if (![IO.File]::Exists($p) -or (Get-Digest $p) -cne $pinned[$name]) {
            throw 'MARS_WINDOW_R4_RECORD'
        }
    }
    $active = [IO.File]::ReadAllText((Join-Path $registry 'active.json')) | ConvertFrom-Json
    $original = [IO.File]::ReadAllText((Join-Path $registry "$reservation-original.json")) | ConvertFrom-Json
    if ($active.reservation -cne $reservation -or $active.operation -cne $id.operation -or
        $active.milestone -cne 'BKL-051' -or $active.coordinatorPid -ne $id.guardianPid -or $original.pid -ne $id.parentPid -or
        $original.creationFiletime.ToString() -cne $id.parentCreationFiletime -or $original.callerPid -ne $id.callerPid) {
        throw 'MARS_WINDOW_R4_BINDING'
    }
    $parent = Get-Process -Id $id.parentPid
    $guardian = Get-Process -Id $id.guardianPid
    if ($parent.HasExited -or $guardian.HasExited -or $parent.SessionId -ne $readerSession -or
        $parent.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $id.parentCreationFiletime) {
        throw 'F06_WINDOW_R4_PROCESS'
    }
}
function Assert-IdleWindow {
    if (![DsgQtWindow]::IsWindowEnabled($hwnd) -or ![DsgQtWindow]::OnlyVisible($id.pid,$hwnd)) {
        throw 'MARS_WINDOW_EXTRA_DIALOG_OR_DISABLED'
    }
}
function Get-WindowFrame {
    $rect = [DsgQtWindow+Rect]::new()
    if (![DsgQtWindow]::GetWindowRect($hwnd,[ref]$rect)) {throw 'QT_WINDOW_RECT'}
    $width = $rect.Right - $rect.Left
    $height = $rect.Bottom - $rect.Top
    if ($width -lt 100 -or $width -gt 1600 -or $height -lt 80 -or $height -gt 1200) {throw 'QT_WINDOW_SIZE'}
    $bitmap = [Drawing.Bitmap]::new($width,$height)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $dc = $graphics.GetHdc()
        try {
            if (![DsgQtWindow]::PrintWindow($hwnd,$dc,2)) {throw 'QT_WINDOW_PRINT'}
        } finally {
            $graphics.ReleaseHdc($dc)
        }
        Assert-Window
        Assert-IdleWindow
        $colors = [Collections.Generic.HashSet[int]]::new()
        for ($y=0; $y -lt $height; $y+=3) {
            for ($x=0; $x -lt $width; $x+=3) {
                $null = $colors.Add($bitmap.GetPixel($x,$y).ToArgb())
            }
        }
        if ($colors.Count -lt 16) {throw 'QT_WINDOW_BLANK'}
        $out = [IO.MemoryStream]::new()
        try {
            $bitmap.Save($out,[Drawing.Imaging.ImageFormat]::Png)
            return [pscustomobject]@{bytes=$out.ToArray();width=$width;height=$height;sampleColors=$colors.Count}
        } finally { $out.Dispose() }
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}
Assert-Reservation
Assert-Window
if ($proc.Path -ine $expectedImage -or (Get-Digest $proc.Path) -cne $expectedImageSha256 -or
    $id.imageSha256 -cne $expectedImageSha256) {throw 'F06_WINDOW_IMAGE'}
Assert-IdleWindow
$foreground = [DsgQtWindow]::GetForegroundWindow()
$result = [ordered]@{pid=$proc.Id;hwnd=$hwnd.ToInt64().ToString();windowClass=$observedClass;creationFiletime=$id.creationFiletime;session=$id.session;reservation=$id.reservation;request=$id.request}
if ($Mode -eq 'Close') {
    if ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() -ge [int64]$id.expiresMs) {
        throw 'QT_CLOSE_EXPIRED'
    }
    if ($id.frameSha256 -cnotmatch '^[a-f0-9]{64}$' -or (Get-Digest $Png) -cne $id.frameSha256) {
        throw 'MARS_WINDOW_FRAME_CHANGED'
    }
    $intent = Join-Path (Split-Path -Parent $Ticket) 'window-close-intent.json'
    $record = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -Compress -InputObject $result))
    try { $once = [IO.File]::Open($intent,'CreateNew','Write','None') }
    catch [IO.IOException] {
        if([IO.File]::Exists($intent)){throw 'MARS_WINDOW_CLOSE_ALREADY_ATTEMPTED'}
        throw
    }
    try { $once.Write($record,0,$record.Length); $once.Flush($true) }
    finally { $once.Dispose() }
    Assert-Reservation
    Assert-Window
    Assert-IdleWindow
    $currentFrame = Get-WindowFrame
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $fresh = [BitConverter]::ToString($sha.ComputeHash($currentFrame.bytes)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($fresh -cne $id.frameSha256) { throw 'F06_WINDOW_VISIBLE_STATE_CHANGED' }
    Assert-Reservation
    Assert-Window
    Assert-IdleWindow
    if ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() -ge [int64]$id.expiresMs) {
        throw 'QT_CLOSE_EXPIRED'
    }
    if (![DsgQtWindow]::PostMessage($hwnd,0x10,[IntPtr]::Zero,[IntPtr]::Zero)) {
        throw 'QT_CLOSE_REJECTED'
    }
    $result.closePosted = $true
    if (!$proc.WaitForExit(7000) -or $proc.ExitCode -ne 0 -or [DsgQtWindow]::IsWindow($hwnd)) {
        throw 'F06_WINDOW_EXIT_UNPROVEN'
    }
    $result.exitCode = $proc.ExitCode
    $result.originalHandleSignaled = $true
    $result.windowAbsent = $true
} elseif ($Mode -eq 'Capture') {
    $observed = Get-WindowFrame
    $out = [IO.File]::Open($Png,'CreateNew','Write','None')
    try { $out.Write($observed.bytes,0,$observed.bytes.Length); $out.Flush($true) }
    finally { $out.Dispose() }
    $result.width = $observed.width
    $result.height = $observed.height
    $result.sampleColors = $observed.sampleColors
}
$result.foregroundAtChecksUnchanged = ($foreground -eq [DsgQtWindow]::GetForegroundWindow())
$result | ConvertTo-Json -Compress
