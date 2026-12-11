param([string]$Root)
$ErrorActionPreference='Stop'
. ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $Root 'Confronta-Acl.ps1'))))
$row=(Get-Content -LiteralPath (Join-Path $Root 'diagnosi-acl-v4.json') -Raw | ConvertFrom-Json).directories |
    Where-Object path -eq 'root'
$expected=$row.expected
$actual=$row.actual
$tests=[Collections.Generic.List[string]]::new()
function Check([string]$Name,[bool]$Pass){
    if(!$Pass){throw $Name}
    $tests.Add($Name)
}
function Reject([string]$Expected,[string]$Descriptor){
    $match=$false
    try{$null=Get-ZtfProtectedAllowAcl $Descriptor}catch{if($_.Exception.Message -cne $Expected){throw};$match=$true}
    Check $Expected $match
}
Check 'observed windows ACE permutation' ($actual -cne $expected -and (Compare-ZtfProtectedAllowAcl $actual $expected))
Check 'owner mismatch' (!(Compare-ZtfProtectedAllowAcl ($actual -replace '^O:BA','O:SY') $expected))
Check 'rights change' (!(Compare-ZtfProtectedAllowAcl ($actual -replace '0x1200a9','0x1301bf') $expected))
Check 'propagation change' (!(Compare-ZtfProtectedAllowAcl ($actual -replace 'OICI;0x1200a9','OI;0x1200a9') $expected))
$one=[regex]::Match($actual,'\(A;OICI;0x1200a9;;;S-[^)]*\)').Value
Check 'additional ACE' (!(Compare-ZtfProtectedAllowAcl ($actual+$one) $expected))
Reject 'ZTF_ACL_EXPLICIT_ALLOW_ONLY' ($actual.Replace($one,$one.Replace('(A;','(D;')))
Reject 'ZTF_ACL_EXPLICIT_ALLOW_ONLY' ($actual.Replace($one,$one.Replace('OICI;','OICIID;')))
Reject 'ZTF_ACL_PROTECTED_DESCRIPTOR' ($actual.Replace('D:P','D:'))
[ordered]@{checks=$tests.ToArray();scmChanged=$false} | ConvertTo-Json -Depth 4
