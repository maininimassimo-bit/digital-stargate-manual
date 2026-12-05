param(
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$Runtime,
    [ValidateRange(1,720)][int]$WaitMinutes=360,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso.'}

$project=Split-Path -Parent $PSScriptRoot
$combine=Join-Path $project 'BKL046-30Dor-A826-finestra-combinazione-20261205'
$archive=Join-Path $combine 'risultato-quattro-pose-rigenerate'
$grid=Join-Path $combine 'griglia-eso-verificata'
$detector=Join-Path $project 'BKL046-30Dor-A826-OH-bande-laterali-20261205\riscontro-a.json'
$script=Join-Path $PSScriptRoot 'verifica-cubo.py'

function Confirm-Inputs {
    if((Get-FileHash -LiteralPath $script).Hash -cne 'A38DE3A879EEF19D42532372CDADCC424DF8F1AA112B8798187B82A7BC20DC05' -or
       (Get-FileHash -LiteralPath $detector).Hash -cne 'AD350B78327C53C510815ACEA0C1A861EB8E57C8CED00CF0E7B2260CA47E0633'){throw 'Verificatore o bande difformi.'}
}

function Read-ArchiveReady($folder) {
    $manifest=Join-Path $folder 'verifica-combinazioni.json'
    $attribution=Join-Path $folder 'attribuzione-OH-posa.json'
    if(!(Test-Path -LiteralPath $manifest -PathType Leaf) -or !(Test-Path -LiteralPath $attribution -PathType Leaf)){
        return
    }
    try{
        $scope=Get-Content -Raw -LiteralPath $attribution | ConvertFrom-Json
    }catch [System.ArgumentException]{
        return
    }
    if(!$scope.archiveReceiptSha256){return}
    $sha=(Get-FileHash -LiteralPath $manifest).Hash.ToLowerInvariant()
    $readback=Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json
    if($scope.archiveReceiptSha256 -cne $sha -or $readback.verifiedMembers -ne 27 -or
       (@($readback.cases.psobject.Properties.Name | Sort-Object) -join '|') -cne 'all|without1|without2|without3|without4'){
        throw 'I cubi non coincidono con la ricevuta della combinazione.'
    }
    return $sha
}

Confirm-Inputs
if($PlanOnly){
    $digest=Read-ArchiveReady $archive
    [ordered]@{waitingForCompleteCubeArchive=(!$digest);comparisonStarted=$false} | ConvertTo-Json -Compress
    return
}

$guardPath=Join-Path $env:LOCALAPPDATA 'DSG-A826-OH-cube-spectral-check.lock'
$guard=[IO.File]::Open($guardPath,'OpenOrCreate','ReadWrite','None')
try{
    $deadline=[datetime]::UtcNow.AddMinutes($WaitMinutes)
    'MONITOR_CONFRONTO_OH_CUBI_AVVIATO'
    do{
        $digest=Read-ArchiveReady $archive
        if($digest){
            Confirm-Inputs
            foreach($tag in 'a','b'){
                $report=Join-Path $PSScriptRoot "cubi-rigenerati-$tag.json"
                if(!(Test-Path -LiteralPath $report)){
                    & $Python -I -S -B $script $Runtime $grid $detector $report --archive $archive --receipt-sha256 $digest
                    if($LASTEXITCODE -ne 0){throw "Confronto fallito per $tag"}
                }
                $readback=Get-Content -Raw -LiteralPath $report | ConvertFrom-Json
                if($readback.archiveReceiptSha256 -cne $digest -or $readback.nativeCombinationsRead -ne 5 -or
                   $readback.distinctDetectorWindowKernels -ne 3){throw "Riscontro incompleto per $tag"}
            }
            $first=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'cubi-rigenerati-a.json')).Hash
            $second=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'cubi-rigenerati-b.json')).Hash
            if($first -cne $second){throw 'Repliche dei cubi difformi.'}
            "CUBI_OH_CONFRONTATI $first"
            return
        }
        Start-Sleep -Seconds 20
    }while([datetime]::UtcNow -lt $deadline)
    'WAITING_FOR_FIVE_A826_CUBES'
}finally{
    $guard.Dispose()
}
