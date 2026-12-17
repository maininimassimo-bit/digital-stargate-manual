param([Parameter(Mandatory=$true)][string]$Report)
$ErrorActionPreference='Stop'
$ref=Join-Path (Split-Path -Parent $PSScriptRoot) 'BKL046-N11B-Drizzle-console-visibile-20261204\inventario-controlli.ps1'
$hash=(Get-FileHash -LiteralPath $ref).Hash
if($hash -cne '0FC2CE87EA7396176771216BE5CF6810BF7372D2060232BD7D9D66A679AAC17E'){throw 'PROBE_SCOPE_CODE_PIN'}
$scope=[IO.File]::ReadAllText($ref)
$boundary=$scope.IndexOf('function Inspect-Tree {',[StringComparison]::Ordinal)
if($boundary -lt 0){throw 'PROBE_SCOPE_CODE_BOUNDARY'}
. ([ScriptBlock]::Create($scope.Substring(0,$boundary)))
Add-Type -AssemblyName Accessibility
if(-not ('N11BQtMsaaRoles' -as [type])){
    Add-Type -ReferencedAssemblies @([Accessibility.IAccessible].Assembly.Location) -TypeDefinition @"
using Accessibility;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class N11BQtMsaaRoles {
    [DllImport("oleacc.dll")]
    private static extern int AccessibleObjectFromWindow(
        IntPtr hwnd, uint objectId, ref Guid iid, [MarshalAs(UnmanagedType.Interface)] out IAccessible accessible);
    [DllImport("oleacc.dll")]
    private static extern int AccessibleChildren(IAccessible container, int start, int count,
        [Out, MarshalAs(UnmanagedType.LPArray, SizeParamIndex=2, ArraySubType=UnmanagedType.Struct)] object[] children,
        out int obtained);
    private static void CountRole(IAccessible node, int child, SortedDictionary<int,int> roles) {
        object value=node.get_accRole(child);
        int id=value is int ? (int)value : -1;
        if(!roles.ContainsKey(id)) roles[id]=0;
        roles[id]++;
    }
    private static void Inspect(IAccessible node, int depth, SortedDictionary<int,int> roles, ref int remaining) {
        if(--remaining<0 || depth>25) throw new InvalidOperationException("PROBE_MSAA_LIMIT");
        CountRole(node,0,roles);
        int size=node.accChildCount;
        if(size<0 || size>10000) throw new InvalidOperationException("PROBE_MSAA_CHILD_LIMIT");
        if(size==0) return;
        var children=new object[size];
        int items;
        int status=AccessibleChildren(node,0,size,children,out items);
        if(status!=0 || items!=size) throw new InvalidOperationException("PROBE_MSAA_CHILD_READ: "+status.ToString("X8"));
        foreach(object child in children) {
            IAccessible next=child as IAccessible;
            if(next!=null) {
                Inspect(next,depth+1,roles,ref remaining);
            } else if (child is int) {
                if(--remaining<0) throw new InvalidOperationException("PROBE_MSAA_LIMIT");
                CountRole(node,(int)child,roles);
            } else {
                throw new InvalidOperationException("PROBE_MSAA_CHILD_TYPE");
            }
        }
    }
    public static SortedDictionary<int,int> Read(IntPtr hwnd) {
        Guid iid=typeof(IAccessible).GUID;
        IAccessible root;
        int status=AccessibleObjectFromWindow(hwnd,0xFFFFFFFCu,ref iid,out root);
        if(status!=0 || root==null) throw new InvalidOperationException("PROBE_MSAA_ROOT: "+status.ToString("X8"));
        var result=new SortedDictionary<int,int>();
        int remaining=10000;
        Inspect(root,0,result,ref remaining);
        return result;
    }
}
"@
}
function Snapshot-Msaa {
    Assert-ReadScope
    $values=[N11BQtMsaaRoles]::Read($window)
    $flat=@(foreach($id in $values.Keys){[ordered]@{role=[int]$id;count=$values[$id]}})
    Assert-ReadScope
    $flat
}
$a=ConvertTo-Json -InputObject @(Snapshot-Msaa) -Compress
$second=@(Snapshot-Msaa)
$b=ConvertTo-Json -InputObject $second -Compress
if($a -cne $b){throw 'PROBE_MSAA_CHANGED'}
$reportData=[ordered]@{
    schema='BKL046_N11B_ORIGINAL_QT_WINDOW_MSAA_INVENTORY_V1'
    host=$env:COMPUTERNAME;reservation=$reservation;processId=$processId;session=$session;creationFiletime=[string]$created
    roles=$second;sameReadbacks=$true;inputSent=$false;consoleContentRead=$false;nativeExecutions=0
}
$json=$reportData|ConvertTo-Json -Depth 7
$target=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {
    $bytes=[Text.Encoding]::UTF8.GetBytes($json+[Environment]::NewLine)
    $target.Write($bytes,0,$bytes.Length)
} finally { $target.Dispose() }
$json
