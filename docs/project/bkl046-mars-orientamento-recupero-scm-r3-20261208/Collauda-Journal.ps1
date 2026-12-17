param([string]$Root)
$ErrorActionPreference='Stop'
. ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $Root 'Journal-Replica.ps1'))))
$fixture=Join-Path $env:LOCALAPPDATA ('DSG-ztf-journal-'+[guid]::NewGuid().ToString('N'))
$null=[IO.Directory]::CreateDirectory($fixture)
$nonce='abcdabcdabcdabcdabcdabcd'
$name=Get-ZtfServiceName $nonce 'arb'
$enroll='expected enroll image'
$sign='expected sign image'
$service=[pscustomobject]@{Name=$name;StartName='NT SERVICE\'+$name;PathName=$enroll}
$tests=[Collections.Generic.List[string]]::new()
function Reject([string]$Reason,[scriptblock]$Action){
    $matched=$false
    try{& $Action}catch{if($_.Exception.Message -cne $Reason){throw};$matched=$true}
    if(!$matched){throw ('Mancato rifiuto '+$Reason)}
    $tests.Add($Reason)
}
function Verify([string]$Name,[bool]$Passed){
    if(!$Passed){throw $Name}
    $tests.Add($Name)
}
try{
    Verify 'before register, service absent' ((Get-ZtfRecoveryDecision $fixture $nonce 'arb' $null $enroll $sign).action -eq 'ABSENT')
    Reject 'ZTF_JOURNAL_UNATTRIBUTED_SERVICE' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign}
    New-ZtfIntent $fixture $nonce 'arb' 'register' $enroll
    Verify 'register intent before effect' ((Get-ZtfRecoveryDecision $fixture $nonce 'arb' $null $enroll $sign).action -eq 'ABSENT')
    Verify 'registration effect without completion marker' ((Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign).action -eq 'DISABLE_STOP_DELETE')
    Reject 'ZTF_JOURNAL_REGISTER_IMAGE' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service 'bad register image' $sign}
    $service.PathName=$sign
    Reject 'ZTF_JOURNAL_UNKNOWN_IMAGE' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign}
    New-ZtfIntent $fixture $nonce 'arb' 'sign' $sign
    Verify 'sign phase visible after controller interruption' ((Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign).image -ceq $sign)
    $service.PathName=$enroll
    Verify 'sign intent persisted before changing ImagePath' ((Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign).image -ceq $enroll)
    Reject 'ZTF_JOURNAL_SIGN_IMAGE' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll 'bad sign image'}
    $service.StartName='LocalSystem'
    Reject 'ZTF_JOURNAL_UNATTRIBUTED_SERVICE' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $service $enroll $sign}
    Remove-Item -LiteralPath (Join-Path $fixture 'arb-register.intent.json')
    Reject 'ZTF_JOURNAL_ORPHAN_SIGN' {Get-ZtfRecoveryDecision $fixture $nonce 'arb' $null $enroll $sign}
    $fresh=Join-Path $fixture 'arb-sign.intent.json'
    [IO.File]::WriteAllText($fresh,'{')
    try {
        $null=Read-ZtfIntent $fixture $nonce 'arb' 'sign'
        throw 'Record troncato erroneamente accettato'
    }catch{
        if($_.Exception.Message -eq 'Record troncato erroneamente accettato'){throw}
        $tests.Add('torn journal rejected')
    }
    [ordered]@{checks=$tests.ToArray();productionMutations=$false;scmStarted=$false} | ConvertTo-Json -Depth 4
}finally{
    foreach($name in 'arb-register.intent.json','arb-sign.intent.json'){
        $leaf=Join-Path $fixture $name
        if(Test-Path -LiteralPath $leaf){Remove-Item -LiteralPath $leaf}
    }
    [IO.Directory]::Delete($fixture,$false)
}
