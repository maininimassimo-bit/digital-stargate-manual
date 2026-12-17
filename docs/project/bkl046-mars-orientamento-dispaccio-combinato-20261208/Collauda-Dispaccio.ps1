param([string]$Root)
$ErrorActionPreference='Stop'
. ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $Root 'Dispaccio-Qt.ps1'))))
$nonce='aabbccddeeffaabbccddeeff'
$pin='a'*64
$tests=[Collections.Generic.List[string]]::new()
function Check([string]$Name,[bool]$Pass){
    if(!$Pass){throw $Name}
    $tests.Add($Name)
}
function Reject([string]$Expected,[scriptblock]$Action){
    $pass=$false
    try{& $Action}catch{if($_.Exception.Message -cne $Expected){throw};$pass=$true}
    Check $Expected $pass
}
$image=New-ZtfQtImage $nonce $pin @('1','2','3') @('4','5','6')
Check 'image targets only derived temporary service' ($image.Contains("DSGZtfR3Op$nonce") -and !$image.Contains('DSGMarsV13Operator'))
Check 'image includes sealed worker' ($image.Contains('SEALED_QT_SCM_WORKER') -and $image.Contains('worker-qt-scm.py'))
Check 'hash and directory identities carried as sequential arguments' ($image.EndsWith("$pin 1 2 3 4 5 6"))
Reject 'ZTF_QT_DISPATCH_SCOPE' {New-ZtfQtImage '..\production' $pin @('1','2','3') @('4','5','6')}
Reject 'ZTF_QT_DISPATCH_SCOPE' {New-ZtfQtImage $nonce 'not-a-digest' @('1','2','3') @('4','5','6')}
Reject 'ZTF_QT_DISPATCH_DIRECTORY_PIN' {New-ZtfQtImage $nonce $pin @('1','2','3') @('4','-5','6')}
Reject 'ZTF_QT_DISPATCH_PREFLIGHT' {Start-ZtfQtReplica $nonce $pin @('1','2','3') @('4','5','6') 'prior' 'O:\unrelated' {return $true}}
Reject 'ZTF_QT_DISPATCH_PREFLIGHT' {
    Start-ZtfQtReplica $nonce $pin @('1','2','3') @('4','5','6') 'prior' ('C:\Program Files\DSG-MARS-ZTF-R3-Lab\'+$nonce+'\journal') {return $false}
}
$fixture=Join-Path $env:LOCALAPPDATA ('DSG-Qt-journal-'+[guid]::NewGuid().ToString('N')+'.json')
try{
    $record=@{nonce=$nonce;imageSha256=(Get-ZtfQtDigest ([Text.Encoding]::UTF8.GetBytes($image)))}
    $journalPin=Write-ZtfQtJournal $fixture $record
    Check 'request intent verified after flush' ($journalPin -ieq (Get-FileHash -LiteralPath $fixture).Hash)
    $collision=$false
    try{$null=Write-ZtfQtJournal $fixture @{nonce='different'}}catch [System.IO.IOException]{$collision=$true}
    Check 'second journal intent cannot overwrite original' ($collision -and $journalPin -ieq (Get-FileHash -LiteralPath $fixture).Hash)
}finally{
    if(Test-Path -LiteralPath $fixture){Remove-Item -LiteralPath $fixture}
}
[ordered]@{checks=$tests.ToArray();scmStarted=$false;pixInsightStarted=$false} | ConvertTo-Json -Depth 4
