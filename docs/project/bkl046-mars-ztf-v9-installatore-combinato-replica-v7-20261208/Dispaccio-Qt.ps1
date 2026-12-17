Set-StrictMode -Version 2

function New-ZtfQtImage([string]$Nonce,[string]$RequestPin,[string[]]$PendingId,[string[]]$OutputId){
    if($Nonce -cnotmatch '^[a-f0-9]{24}$' -or $RequestPin -cnotmatch '^[a-f0-9]{64}$'){
        throw 'ZTF_QT_DISPATCH_SCOPE'
    }
    if($PendingId.Count -ne 3 -or $OutputId.Count -ne 3 -or
       @(@($PendingId)+@($OutputId) | Where-Object {$_ -cnotmatch '^[0-9]{1,24}$'}).Count){
        throw 'ZTF_QT_DISPATCH_DIRECTORY_PIN'
    }
    $python='C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
    $root='C:/Program Files/DSG-MARS-ZTF-R3-Lab/'+$Nonce
    $path=$root+'/worker-qt-scm.py'
    $pin='84ff042645552f7318155c4f92f1ae0433739fbe73298228d21b26bfffbdf78a'
    $service='DSGZtfR3Op'+$Nonce
    $code="from pathlib import Path;import hashlib,sys;p=Path('$path');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='$pin';sys.path.insert(0,str(p.parent));exec(compile(b,str(p),'exec'),{'__file__':str(p),'__name__':'__main__','SEALED_QT_SCM_WORKER':b})"
    '"'+$python+'" -I -S -B -c "'+$code+'" '+$Nonce+' '+$service+' '+$RequestPin+' '+((@($PendingId)+@($OutputId)) -join ' ')
}

function Get-ZtfQtDigest([byte[]]$Bytes){
    $sha=[Security.Cryptography.SHA256]::Create()
    try{[BitConverter]::ToString($sha.ComputeHash($Bytes)).Replace('-','').ToLowerInvariant()}
    finally{$sha.Dispose()}
}

function Write-ZtfQtJournal([string]$Path,$Record){
    $raw=[Text.Encoding]::UTF8.GetBytes(($Record|ConvertTo-Json -Depth 6 -Compress))
    $stream=[IO.File]::Open($Path,'CreateNew','Write','None')
    try{
        $stream.Write($raw,0,$raw.Length)
        $stream.Flush($true)
    }finally{$stream.Dispose()}
    if((Get-ZtfQtDigest ([IO.File]::ReadAllBytes($Path))) -cne (Get-ZtfQtDigest $raw)){
        throw 'ZTF_QT_DISPATCH_JOURNAL_READBACK'
    }
    Get-ZtfQtDigest $raw
}

function Start-ZtfQtReplica([string]$Nonce,[string]$RequestPin,[string[]]$PendingId,[string[]]$OutputId,
                          [string]$PreviousImage,[string]$Journal,[scriptblock]$Preflight){
    $image=New-ZtfQtImage $Nonce $RequestPin $PendingId $OutputId
    $root='C:\Program Files\DSG-MARS-ZTF-R3-Lab\'+$Nonce
    $name='DSGZtfR3Op'+$Nonce
    if($Journal -cne (Join-Path $root 'journal') -or !$PreviousImage -or (& $Preflight) -ne $true){
        throw 'ZTF_QT_DISPATCH_PREFLIGHT'
    }
    $dacl='D:(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCRC;;;AU)'
    $state=Get-CimInstance Win32_Service -Filter ("Name='"+$name+"'") -ErrorAction Stop
    if(!$state -or $state.ProcessId -ne 0 -or $state.State -cne 'Stopped' -or $state.PathName -cne $PreviousImage){
        throw 'ZTF_QT_DISPATCH_SERVICE_BASELINE'
    }
    [DsgZtfR3ReplicaScm]::Verify($name,$PreviousImage,$dacl,4)
    $imagePin=Get-ZtfQtDigest ([Text.Encoding]::UTF8.GetBytes($image))
    $intent=[ordered]@{schema='ZTF_QT_SCM_DISPATCH_INTENT_V1';nonce=$Nonce;name=$name;previous=$PreviousImage;
        image=$image;imageSha256=$imagePin;requestSha256=$RequestPin;pendingIdentity=$PendingId;outputIdentity=$OutputId}
    $intentPin=Write-ZtfQtJournal (Join-Path $Journal 'qt-dispatch-intent.json') $intent
    [DsgZtfR3ReplicaScm]::SetPhase($name,$PreviousImage,$image,4)
    try{
        if((& $Preflight) -ne $true){throw 'ZTF_QT_DISPATCH_PREFLIGHT_DRIFT'}
        [DsgZtfR3ReplicaScm]::SetPhase($name,$image,$image,3)
        [DsgZtfR3ReplicaScm]::Verify($name,$image,$dacl,3)
        $code=[DsgZtfR3ReplicaScm]::Start($name)
        $result=[ordered]@{schema='ZTF_QT_SCM_DISPATCH_RETURN_V1';nonce=$Nonce;name=$name;
            requestSha256=$RequestPin;intentSha256=$intentPin;imageSha256=$imagePin;nativeStart=$code}
        $null=Write-ZtfQtJournal (Join-Path $Journal 'qt-dispatch-return.json') $result
        if($code -ne 0){throw ('ZTF_QT_DISPATCH_NATIVE_START '+$code)}
        [pscustomobject]$result
    }catch{
        [DsgZtfR3ReplicaScm]::Disable($name,$image)
        throw
    }
}
