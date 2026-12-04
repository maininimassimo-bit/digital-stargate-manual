param([Parameter(Mandatory=$true)][string]$Report)
$ErrorActionPreference='Stop'
$ref=Join-Path (Split-Path -Parent $PSScriptRoot) 'BKL046-N11B-Drizzle-console-visibile-20261204\inventario-controlli.ps1'
$hash=(Get-FileHash -LiteralPath $ref).Hash
if($hash -cne '0FC2CE87EA7396176771216BE5CF6810BF7372D2060232BD7D9D66A679AAC17E'){throw 'PROBE_SCOPE_CODE_PIN'}
$scope=[IO.File]::ReadAllText($ref)
$boundary=$scope.IndexOf('function Inspect-Tree {',[StringComparison]::Ordinal)
if($boundary -lt 0){throw 'PROBE_SCOPE_CODE_BOUNDARY'}
. ([ScriptBlock]::Create($scope.Substring(0,$boundary)))
if(-not ('N11BQtNativeChildren' -as [type])){
    Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
public static class N11BQtNativeChildren {
    private delegate bool Visit(IntPtr hwnd, IntPtr args);
    [DllImport("user32.dll", SetLastError=true)]
    private static extern bool EnumChildWindows(IntPtr parent, Visit visit, IntPtr args);
    [DllImport("user32.dll", SetLastError=true)]
    private static extern uint GetWindowThreadProcessId(IntPtr handle, out uint pid);
    [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern int GetClassName(IntPtr hwnd, StringBuilder cls, int size);
    public static string[] Read(IntPtr parent, uint pid) {
        var classes = new List<string>();
        Visit visitor = delegate(IntPtr hwnd, IntPtr args) {
            uint owner;
            if (GetWindowThreadProcessId(hwnd, out owner) != 0 && owner == pid) {
                var cls = new StringBuilder(256);
                if (GetClassName(hwnd, cls, cls.Capacity) != 0) classes.Add(cls.ToString());
            }
            return classes.Count <= 10000;
        };
        EnumChildWindows(parent, visitor, IntPtr.Zero);
        if (classes.Count > 10000) throw new InvalidOperationException("PROBE_NATIVE_CAP");
        return classes.ToArray();
    }
}
"@
}
function Read-ProviderMetadata {
    Assert-ReadScope
    $root=[Windows.Automation.AutomationElement]::FromHandle($window)
    if($root.Current.ProcessId -ne $processId -or [long]$root.Current.NativeWindowHandle -ne $window.ToInt64()){
        throw 'PROBE_WINDOW_OWNER'
    }
    $filter=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ProcessIdProperty,$processId)
    $nodes=$root.FindAll([Windows.Automation.TreeScope]::Descendants,$filter)
    if($nodes.Count -gt 10000){throw 'PROBE_TREE_CAP'}
    $patterns=@{}
    $types=@{}
    $selectors=@()
    $readOnlyValueCount=0
    $textControls=0
    $documentControls=0
    $editControls=0
    $selectorPattern='(?i)console|terminal|process.?output|AHWContents'
    foreach($node in $nodes){
        $cur=$node.Current
        $programmaticType=$cur.ControlType.ProgrammaticName
        switch($programmaticType){
            'ControlType.Text' {$textControls++}
            'ControlType.Document' {$documentControls++}
            'ControlType.Edit' {$editControls++}
        }
        if(!$types.ContainsKey($programmaticType)){$types[$programmaticType]=0}
        $types[$programmaticType]++
        $ap=@($node.GetSupportedPatterns()|ForEach-Object {$_.ProgrammaticName}|Sort-Object -Unique)
        foreach($key in $ap){
            if(!$patterns.ContainsKey($key)){$patterns[$key]=0}
            $patterns[$key]++
        }
        $vp=$null
        if($node.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$vp) -and $vp.Current.IsReadOnly){
            $readOnlyValueCount++
        }
        if($cur.AutomationId -match $selectorPattern -or $cur.ClassName -match $selectorPattern){
            $selectors+=[ordered]@{control=$programmaticType;patterns=$ap;offscreen=$cur.IsOffscreen}
        }
    }
    $native=@([N11BQtNativeChildren]::Read($window,[uint32]$processId) | Group-Object |
        Sort-Object Name | ForEach-Object { [ordered]@{class=$_.Name;count=$_.Count} })
    Assert-ReadScope
    [ordered]@{
        count=$nodes.Count;patterns=@($patterns.GetEnumerator()|Sort-Object Key|ForEach-Object{[ordered]@{name=$_.Key;count=$_.Value}})
        controlTypes=@($types.GetEnumerator()|Sort-Object Key|ForEach-Object{[ordered]@{name=$_.Key;count=$_.Value}})
        readOnlyValueCount=$readOnlyValueCount;textControls=$textControls;documentControls=$documentControls;editControls=$editControls
        candidateSelectors=$selectors;nativeDescendantClasses=$native
    }
}
$a=Read-ProviderMetadata
$b=Read-ProviderMetadata
if(($a|ConvertTo-Json -Compress -Depth 7) -cne ($b|ConvertTo-Json -Compress -Depth 7)){throw 'PROBE_READBACK_DIFFERENT'}
$doc=[ordered]@{
    schema='BKL046_N11B_ORIGINAL_QT_WINDOW_PROVIDER_INVENTORY_V1'
    host=$env:COMPUTERNAME;reservation=$reservation;processId=$processId;session=$session;creationFiletime=[string]$created
    providers=$b;readbacksEqual=$true;inputSent=$false;consoleContentRead=$false;nativeExecutions=0
}
$json=$doc|ConvertTo-Json -Depth 9
$target=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {
    $bytes=[Text.Encoding]::UTF8.GetBytes($json+[Environment]::NewLine)
    $target.Write($bytes,0,$bytes.Length)
} finally { $target.Dispose() }
$json
