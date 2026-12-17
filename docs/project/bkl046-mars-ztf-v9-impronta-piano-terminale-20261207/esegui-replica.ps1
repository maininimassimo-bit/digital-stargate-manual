$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') {
    throw 'Eseguire la replica su DSG-Shared.'
}
$replica = Join-Path $PSScriptRoot 'replica'
$runtime = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies'
$python = Join-Path $runtime 'python\python.exe'
$node = Join-Path $runtime 'node\bin\node.exe'
$installato = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$guardiano = 'O:\BKL046-MARS-DECam-Gaia-chiusura-v1\guardian.py'
$custodia = 'O:\BKL046-MARS-DECam-custodia-pre-MGC-20261203\custodia_output.py'
$windows = 'O:\BKL046-MARS-DECam-Gaia-custodia-v1\custodia_gaia.py'
$moduli = 'O:\BKL046-ACS-WFC-runtime-7.2.0'
& $python -I -S -B (Join-Path $replica 'collauda.py') 'O:\' $installato --test $guardiano 'O:\' $node $moduli $custodia $windows $replica
if ($LASTEXITCODE -ne 0) {
    throw "Replica interrotta (codice $LASTEXITCODE)."
}
