Set-StrictMode -Version 2
function Get-ZtfDigest([byte[]]$Raw){
    $sha=[Security.Cryptography.SHA256]::Create()
    try{[BitConverter]::ToString($sha.ComputeHash($Raw)).Replace('-','').ToLowerInvariant()}
    finally{$sha.Dispose()}
}
function Get-ZtfServiceName([string]$Nonce,[string]$Role){
    if($Nonce -cnotmatch '^[a-f0-9]{24}$'){throw 'ZTF_JOURNAL_NONCE'}
    $suffix=@{arb='Arb';rq='Rq';deployment='Dep';operator='Op'}[$Role]
    if(!$suffix -or $Role -cnotin @('arb','rq','deployment','operator')){throw 'ZTF_JOURNAL_ROLE'}
    'DSGZtfR3'+$suffix+$Nonce
}
function New-ZtfIntent([string]$Journal,[string]$Nonce,[string]$Role,[string]$Event,[string]$Image){
    $name=Get-ZtfServiceName $Nonce $Role
    if($Event -cnotin @('register','sign') -or !$Image -or $Image.Length -gt 4096){throw 'ZTF_JOURNAL_EVENT'}
    $leaf=Join-Path $Journal ($Role+'-'+$Event+'.intent.json')
    $record=[ordered]@{schema='ZTF_SCM_REPLICA_INTENT_V1';nonce=$Nonce;role=$Role;event=$Event;service=$name;image=$Image}
    $bytes=[Text.Encoding]::UTF8.GetBytes(($record|ConvertTo-Json -Compress))
    $stream=[IO.File]::Open($leaf,'CreateNew','Write','None')
    try{
        $stream.Write($bytes,0,$bytes.Length)
        $stream.Flush($true)
    }finally{$stream.Dispose()}
    if((Get-ZtfDigest ([IO.File]::ReadAllBytes($leaf))) -cne (Get-ZtfDigest $bytes)){
        throw 'ZTF_JOURNAL_WRITE_DRIFT'
    }
}
function Read-ZtfIntent([string]$Journal,[string]$Nonce,[string]$Role,[string]$Event){
    $name=Get-ZtfServiceName $Nonce $Role
    if($Event -cnotin @('register','sign')){throw 'ZTF_JOURNAL_EVENT'}
    $leaf=Join-Path $Journal ($Role+'-'+$Event+'.intent.json')
    if(!(Test-Path -LiteralPath $leaf)){return}
    $item=Get-Item -LiteralPath $leaf -Force
    if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
       $item.Length -lt 1 -or $item.Length -gt 8192){throw 'ZTF_JOURNAL_OBJECT'}
    $bytes=[IO.File]::ReadAllBytes($leaf)
    if($bytes.Length -ne $item.Length){throw 'ZTF_JOURNAL_READ_DRIFT'}
    $record=[Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
    if($record.schema -cne 'ZTF_SCM_REPLICA_INTENT_V1' -or $record.nonce -cne $Nonce -or
       $record.role -cne $Role -or $record.event -cne $Event -or $record.service -cne $name -or
       $record.image -isnot [string] -or !$record.image -or $record.image.Length -gt 4096){
        throw 'ZTF_JOURNAL_BINDING'
    }
    $record
}
function Get-ZtfRecoveryDecision([string]$Journal,[string]$Nonce,[string]$Role,$Observed,
                                 [string]$ExpectedEnrollImage,[string]$ExpectedSignImage){
    $name=Get-ZtfServiceName $Nonce $Role
    $register=Read-ZtfIntent $Journal $Nonce $Role 'register'
    $sign=Read-ZtfIntent $Journal $Nonce $Role 'sign'
    if($sign -and !$register){throw 'ZTF_JOURNAL_ORPHAN_SIGN'}
    if($register -and (!$ExpectedEnrollImage -or $register.image -cne $ExpectedEnrollImage)){
        throw 'ZTF_JOURNAL_REGISTER_IMAGE'
    }
    if($sign -and (!$ExpectedSignImage -or $sign.image -cne $ExpectedSignImage)){
        throw 'ZTF_JOURNAL_SIGN_IMAGE'
    }
    if(!$Observed){return [pscustomobject]@{action='ABSENT';name=$name;image=$null}}
    if(!$register -or $Observed.Name -cne $name -or $Observed.StartName -ine ('NT SERVICE\'+$name)){
        throw 'ZTF_JOURNAL_UNATTRIBUTED_SERVICE'
    }
    $allowed=@($register.image)
    if($sign){$allowed+=@($sign.image)}
    if($Observed.PathName -cnotin $allowed){throw 'ZTF_JOURNAL_UNKNOWN_IMAGE'}
    [pscustomobject]@{action='DISABLE_STOP_DELETE';name=$name;image=$Observed.PathName}
}
