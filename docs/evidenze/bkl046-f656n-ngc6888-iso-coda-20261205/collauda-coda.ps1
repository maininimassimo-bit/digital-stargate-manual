param([Parameter(Mandatory)][string]$Python,[Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$null=. (Join-Path $PSScriptRoot 'passa-da-ngc288-a-ngc6888.ps1') -Python $Python -PlanOnly
$root=Join-Path ([IO.Path]::GetTempPath()) ('DSG-NGC6888-handoff-'+[guid]::NewGuid().ToString('N'))
$inner=Join-Path $root 'result'
$null=New-Item -ItemType Directory -Path $inner
$meta=Join-Path $root 'esito-guest.json'
$serial=Join-Path $root 'serial.log'
$terminal=Join-Path $inner 'exit.txt'
$utf8=[Text.UTF8Encoding]::new($false)
try{
    if(Read-Predecessor $root){throw 'Ricevuta mancante accettata.'}
    [IO.File]::WriteAllText($terminal,'0',$utf8)
    $snapshot=[ordered]@{guestExit=0;files=@{'result/exit.txt'=@{
        bytes=(Get-Item -LiteralPath $terminal).Length
        sha256=(Get-FileHash -LiteralPath $terminal).Hash.ToLowerInvariant()
    }}}
    [IO.File]::WriteAllText($meta,($snapshot|ConvertTo-Json -Depth 4),$utf8)
    if(Read-Predecessor $root){throw 'Seriale mancante accettato.'}
    [IO.File]::WriteAllText($serial,'fixture',$utf8)
    $valid=Read-Predecessor $root
    if(!$valid -or $valid.exit -ne 0){throw 'Completamento coerente respinto.'}
    [IO.File]::WriteAllText($terminal,'1',$utf8)
    try{
        $null=Read-Predecessor $root
        throw 'Ricevuta alterata accettata.'
    }catch{
        if($_.Exception.Message -cne 'Esito terminale NGC 288 non verificabile.'){throw}
    }
    $snapshot.guestExit=1
    $snapshot.files.'result/exit.txt'.sha256=(Get-FileHash -LiteralPath $terminal).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($meta,($snapshot|ConvertTo-Json -Depth 4),$utf8)
    $failure=Read-Predecessor $root
    if(!$failure -or $failure.exit -ne 1){throw 'Errore terminale autentico respinto.'}
    $verdict=[ordered]@{
        simulated=$true
        cases=@('missingReceipt','missingSerial','consistentSuccess','changedExitFile','consistentFailure')
        guestStarted=$false
    } | ConvertTo-Json -Depth 4
    $stream=[IO.File]::Open($Output,'CreateNew','Write','None')
    try{
        $bytes=$utf8.GetBytes($verdict+[char]10)
        $stream.Write($bytes,0,$bytes.Length)
    }finally{$stream.Dispose()}
}finally{
    foreach($path in $terminal,$serial,$meta,$inner,$root){
        if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}
    }
}
