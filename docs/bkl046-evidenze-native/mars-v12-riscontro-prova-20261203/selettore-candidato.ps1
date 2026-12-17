param([string]$Ticket)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class DsgFormatConsole {
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr hwnd, uint flag);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hwnd,System.Text.StringBuilder text,int count);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hwnd,System.Text.StringBuilder text,int count);
}
"@
$id=[IO.File]::ReadAllText($Ticket) | ConvertFrom-Json
$proc=Get-Process -Id $id.pid
$hwnd=[IntPtr]([Int64]$id.hwnd)
$session=(Get-Process -Id $PID).SessionId
$sha=[Security.Cryptography.SHA256]::Create()
function Assert-Identity {
    $proc.Refresh()
    $owner=[uint32]0
    if($proc.HasExited -or $id.session -le 0 -or $proc.SessionId -ne $id.session -or $session -ne $id.session -or
       $proc.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $id.creationFiletime -or
       [DsgFormatConsole]::GetWindowThreadProcessId($hwnd,[ref]$owner) -eq 0 -or $owner -ne $id.pid -or
       [DsgFormatConsole]::GetAncestor($hwnd,2) -ne $hwnd -or ![DsgFormatConsole]::IsWindowVisible($hwnd)){
        throw 'MARS_CONSOLE_PROCESS_IDENTITY'
    }
}
function Find-Transcript {
    $element=[Windows.Automation.AutomationElement]::FromHandle($hwnd)
    if($element.Current.ProcessId -ne $id.pid){throw 'MARS_QUALIFY_ROOT'}
    $scoped=[Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::ProcessIdProperty,[int]$id.pid)
    $found=$element.FindAll([Windows.Automation.TreeScope]::Descendants,$scoped)
    if($found.Count -gt 256){throw 'MARS_QUALIFY_TREE_BUDGET'}
    $expectedAutomationId='pi::PixInsightApplication.MWContainer.MWContainer.AHWContainer.AHWContents.CWContainer.CWConsole'
    $expectedClass='pi::PixInsightConsole'
    $hits=[Collections.Generic.List[object]]::new()
    foreach($control in $found){
        $current=$control.Current
        if($current.IsOffscreen -or $current.IsPassword -or $current.ProcessId -ne $id.pid -or $current.AutomationId -cne $expectedAutomationId -or $current.ClassName -cne $expectedClass){continue}
        $pattern=$null
        if(!$control.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$pattern)){continue}
        $range=$pattern.DocumentRange
        if($range.GetAttributeValue([Windows.Automation.TextPattern]::IsReadOnlyAttribute) -ne $true){continue}
        $transcript=$range.GetText(65537)
        if($transcript.Length -gt 65536){throw 'MARS_QUALIFY_TRANSCRIPT_LIMIT'}
        $patternRows=@($transcript -split '\r?\n' | Where-Object { $_.Contains($prefix) })
        if($patternRows.Count -eq 0){continue}
        if($patternRows.Count -ne 1 -or $patternRows[0] -cne $expected){throw 'MARS_QUALIFY_MARKER_BINDING'}
        if($current.AutomationId -cne $expectedAutomationId -or [string]::IsNullOrWhiteSpace($current.ClassName)){
            throw 'MARS_QUALIFY_SELECTOR_MISSING'
        }
        $digest=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($transcript))).Replace('-','').ToLowerInvariant()
        $hits.Add([pscustomobject]@{name=$current.AutomationId;className=$current.ClassName;
                 runtimeId=($control.GetRuntimeId() -join ',');consoleSha256=$digest;length=$transcript.Length;
                 transcriptBase64=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($transcript))})
    }
    if($hits.Count -eq 0){return}
    if($hits.Count -ne 1){throw 'MARS_QUALIFY_TRANSCRIPT_NOT_UNIQUE'}
    $lookup=[Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::AutomationIdProperty,$hits[0].name)
    $sameName=$element.FindAll([Windows.Automation.TreeScope]::Descendants,$lookup)
    if($sameName.Count -ne 1 -or $sameName[0].Current.ProcessId -ne $id.pid -or
       $sameName[0].Current.ClassName -cne $hits[0].className -or
       ($sameName[0].GetRuntimeId() -join ',') -cne $hits[0].runtimeId){
        throw 'MARS_QUALIFY_NAME_NOT_UNIQUE'
    }
    $hits[0]
}
try {
    if($id.reservation -cnotmatch '^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$' -or
       $id.nonce -cnotmatch '^[a-f0-9]{32}$' -or $id.imageSha256 -cnotmatch '^[a-f0-9]{64}$'){
        throw 'MARS_QUALIFY_SCOPE'
    }
    $prefix='DSG_BKL046_MARS_UI_QUALIFY_V1'
    $expected="$prefix $($id.reservation) $($id.nonce)"
    Assert-Identity
    $binary=[IO.File]::OpenRead($proc.Path)
    try { $imageHash=[BitConverter]::ToString($sha.ComputeHash($binary)).Replace('-','').ToLowerInvariant() }
    finally { $binary.Dispose() }
    if($imageHash -cne $id.imageSha256){throw 'MARS_CONSOLE_IMAGE'}
    $wait=[Diagnostics.Stopwatch]::StartNew()
    do {
        Assert-Identity
        $first=Find-Transcript
        if($first){break}
        if($wait.ElapsedMilliseconds -ge 5000){throw 'MARS_QUALIFY_TRANSCRIPT_ABSENT'}
        Start-Sleep -Milliseconds 125
    } while($true)
    Assert-Identity
    $second=Find-Transcript
    if(!$second){throw 'MARS_QUALIFY_TRANSCRIPT_CHANGED'}
    Assert-Identity
    foreach($field in 'name','className','runtimeId','consoleSha256','length','transcriptBase64'){
        if($first.$field -cne $second.$field){throw 'MARS_QUALIFY_TRANSCRIPT_CHANGED'}
    }
    $title=[Text.StringBuilder]::new(200)
    $class=[Text.StringBuilder]::new(256)
    if([DsgFormatConsole]::GetWindowText($hwnd,$title,$title.Capacity) -le 0 -or
       [DsgFormatConsole]::GetClassName($hwnd,$class,$class.Capacity) -le 0){throw 'MARS_QUALIFY_WINDOW_FIELDS'}
    Assert-Identity
    [ordered]@{pid=$proc.Id;hwnd=$id.hwnd;creationFiletime=$id.creationFiletime;session=$session;
        reservation=$id.reservation;title=$title.ToString();windowClass=$class.ToString();
        consoleName=$second.name;consoleClass=$second.className;consoleSha256=$second.consoleSha256;
        imageSha256=$imageHash;matchedMarker=$true;transcriptBase64=$second.transcriptBase64} | ConvertTo-Json -Compress
} finally {
    $sha.Dispose()
}
