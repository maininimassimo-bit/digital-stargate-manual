param([string]$Mode,[string]$Transcript)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class DsgFixtureWindow {
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hwnd,StringBuilder name,int limit);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
}
"@
$window=[Windows.Window]::new()
$window.Title='Testimone UIA BKL-046'
$window.Width=620
$window.Height=200
$window.ShowActivated=$false
$stack=[Windows.Controls.StackPanel]::new()
$window.Content=$stack
function Add-Box([string]$Id,[string]$Name,[string]$Text,[bool]$ReadOnly) {
    $box=[Windows.Controls.TextBox]::new()
    $box.Text=$Text
    $box.IsReadOnly=$ReadOnly
    [Windows.Automation.AutomationProperties]::SetName($box,$Name)
    [Windows.Automation.AutomationProperties]::SetAutomationId($box,$Id)
    $null=$stack.Children.Add($box)
    return $box
}
$console=Add-Box 'DSGTranscript' 'Console output' $Transcript $true
$command=Add-Box 'DSGCommand' 'Console input' $(if($Mode -eq 'Busy'){'pending'}else{''}) $false
if($Mode -ne 'WorkspaceChanged'){
    $null=Add-Box 'DSGEmptyWorkspace' 'Empty workspace' 'No image' $true
}
$window.Show()
$window.UpdateLayout()
    $p=[Diagnostics.Process]::GetCurrentProcess()
    $handle=[Windows.Interop.WindowInteropHelper]::new($window).Handle
    $name=[Text.StringBuilder]::new(256)
    $null=[DsgFixtureWindow]::GetClassName($handle,$name,$name.Capacity)
    $childPid=[uint32]0
    $thread=[DsgFixtureWindow]::GetWindowThreadProcessId($handle,[ref]$childPid)
    [ordered]@{pid=$PID;hwnd=$handle.ToInt64();session=$p.SessionId;threadId=$thread;
        creationFiletime=$p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString();windowClass=$name.ToString();
        exe=$p.Path;title=$window.Title} | ConvertTo-Json -Compress
    [Console]::Out.Flush()
$timer=[Windows.Threading.DispatcherTimer]::new()
$timer.Interval=[TimeSpan]::FromSeconds(10)
$timer.add_Tick({$timer.Stop();$window.Close();[Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown()})
$timer.Start()
[Windows.Threading.Dispatcher]::Run()
