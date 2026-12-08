param([string]$Root)
$ErrorActionPreference='Stop'
$bytes=[IO.File]::ReadAllBytes((Join-Path $Root 'ReplicaObject.cs'))
Add-Type -TypeDefinition ([Text.Encoding]::UTF8.GetString($bytes))
. ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $Root 'Custodia-Replica.ps1'))))
$fixture=Join-Path $env:LOCALAPPDATA ('DSG-ztf-custodia-'+[guid]::NewGuid().ToString('N'))
$dir=Join-Path $fixture 'replica'
$leaf=Join-Path $dir 'file.txt'
$replacement=$leaf+'.replacement'
$foreign=Join-Path $dir 'foreign.txt'
$tests=[Collections.Generic.List[string]]::new()
function Reject([string]$Reason,[scriptblock]$Action){
    $matched=$false
    try{& $Action}catch{if($_.Exception.Message -cne $Reason){throw};$matched=$true}
    if(!$matched){throw ('Mancato rifiuto '+$Reason)}
    $tests.Add($Reason)
}
$null=[IO.Directory]::CreateDirectory($dir)
try{
    [IO.File]::WriteAllText($leaf,'original')
    $file=Get-ZtfReplicaObject $leaf $false
    $knownDir=Get-ZtfReplicaObject $dir $true
    $badSecurity=[pscustomobject]@{path=$leaf;directory=$false;security='forged';identity=$file.identity}
    Reject 'ZTF_OBJECT_SECURITY_DRIFT' {Remove-ZtfReplicaObject $fixture $badSecurity}
    Reject 'ZTF_OBJECT_OUTSIDE_ROOT' {Remove-ZtfReplicaObject (Join-Path $fixture 'other') $file}
    [IO.File]::Move($leaf,$replacement)
    [IO.File]::WriteAllText($leaf,'foreign replacement')
    Reject 'ZTF_OBJECT_IDENTITY_DRIFT' {Remove-ZtfReplicaObject $fixture $file}
    if([IO.File]::ReadAllText($leaf) -cne 'foreign replacement'){throw 'Sostituto modificato'}
    [IO.File]::Delete($leaf)
    [IO.File]::Move($replacement,$leaf)
    Remove-ZtfReplicaObject $fixture $file
    $tests.Add('verified original removed by native handle')
    [IO.File]::WriteAllText($foreign,'foreign file')
    $refused=$false
    try{Remove-ZtfReplicaObject $fixture $knownDir}catch{$refused=$true}
    if(!$refused -or !(Test-Path -LiteralPath $foreign)){throw 'Rimozione directory non vuota'}
    $tests.Add('unknown file and non-empty directory preserved')
    [IO.File]::Delete($foreign)
    Remove-ZtfReplicaObject $fixture $knownDir
    $tests.Add('verified empty directory removed by native handle')
    [ordered]@{checks=$tests.ToArray();productionMutations=$false;scmStarted=$false} | ConvertTo-Json -Depth 4
}finally{
    foreach($path in $leaf,$replacement,$foreign){
        if(Test-Path -LiteralPath $path){[IO.File]::Delete($path)}
    }
    if(Test-Path -LiteralPath $dir){[IO.Directory]::Delete($dir,$false)}
    [IO.Directory]::Delete($fixture,$false)
}
