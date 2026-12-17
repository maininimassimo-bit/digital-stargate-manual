param(
    [Parameter(Mandatory = $true)]
    [string] $ReplicaPath
)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') {
    throw 'La replica richiede DSG-Shared.'
}

$root = $PSScriptRoot
$py = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$node = (Get-Command node.exe).Source
& $py -I -S -B (Join-Path $root 'prepara.py') $ReplicaPath
if ($LASTEXITCODE) {
    throw 'Preparazione della replica fallita.'
}

$arguments = @(
    (Join-Path $ReplicaPath 'collauda.py')
    'O:\'
    'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
    '--test'
    'O:\BKL046-MARS-DECam-Gaia-parent-R4-v1\guardian.py'
    'O:\'
    $node
    'O:\BKL046-ACS-WFC-runtime-7.2.0'
    'O:\BKL046-MARS-DECam-custodia-pre-MGC-20261203\custodia_output.py'
    'O:\BKL046-MARS-DECam-Gaia-custodia-v1\custodia_gaia.py'
    $ReplicaPath
)
& $py -I -S -B @arguments
if ($LASTEXITCODE) {
    throw 'Collaudo R4 in replica fallito.'
}
