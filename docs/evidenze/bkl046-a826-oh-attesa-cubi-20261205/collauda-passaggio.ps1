param([Parameter(Mandatory)][string]$Python,[Parameter(Mandatory)][string]$Runtime,[Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$null=. (Join-Path $PSScriptRoot 'passa-ai-cubi-rigenerati.ps1') -Python $Python -Runtime $Runtime -PlanOnly
$folder=Join-Path ([IO.Path]::GetTempPath()) ('DSG-A826-handoff-'+[guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $folder
$a=Join-Path $folder 'verifica-combinazioni.json'
$b=Join-Path $folder 'attribuzione-OH-posa.json'
$encoding=[Text.UTF8Encoding]::new($false)
try{
    if(Read-ArchiveReady $folder){throw 'Assenza ricevuta accettata.'}
    $original=[ordered]@{verifiedMembers=27;cases=@{all=@{};without1=@{};without2=@{};without3=@{};without4=@{}}}
    [IO.File]::WriteAllText($a,($original|ConvertTo-Json -Depth 4),$encoding)
    if(Read-ArchiveReady $folder){throw 'Assenza attribuzione accettata.'}
    $sha=(Get-FileHash -LiteralPath $a).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($b,(@{archiveReceiptSha256=$sha}|ConvertTo-Json),$encoding)
    if((Read-ArchiveReady $folder) -cne $sha){throw 'Ricevuta valida respinta.'}
    $original.cases.Remove('without4')
    [IO.File]::WriteAllText($a,($original|ConvertTo-Json -Depth 4),$encoding)
    try{
        $null=Read-ArchiveReady $folder
        throw 'Ricevuta cambiata accettata.'
    }catch{
        if($_.Exception.Message -cne 'I cubi non coincidono con la ricevuta della combinazione.'){throw}
    }
    $wrong=(Get-FileHash -LiteralPath $a).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($b,(@{archiveReceiptSha256=$wrong}|ConvertTo-Json),$encoding)
    try{
        $null=Read-ArchiveReady $folder
        throw 'Insieme incompleto con impronta aggiornata accettato.'
    }catch{
        if($_.Exception.Message -cne 'I cubi non coincidono con la ricevuta della combinazione.'){throw}
    }
    $summary=[ordered]@{cases=@('receiptAbsent','attributionAbsent','consistentArchive','tamperedReceipt','incompleteRehashedArchive')
        synthetic=$true;comparisonStarted=$false} | ConvertTo-Json -Depth 4
    $fh=[IO.File]::Open($Output,'CreateNew','Write','None')
    try{$bytes=$encoding.GetBytes($summary+[char]10);$fh.Write($bytes,0,$bytes.Length)}finally{$fh.Dispose()}
}finally{
    foreach($path in $a,$b,$folder){if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}}
}
