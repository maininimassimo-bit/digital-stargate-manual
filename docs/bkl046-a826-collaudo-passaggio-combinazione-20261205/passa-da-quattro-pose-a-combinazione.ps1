param(
  [Parameter(Mandatory)][string]$Project,
  [Parameter(Mandatory)][string]$Python,
  [Parameter(Mandatory)][string]$Runtime,
  [Parameter(Mandatory)][string]$Local,
  [ValidateRange(1,180)][int]$WaitMinutes=180,
  [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$combined=Join-Path $Project 'BKL046-30Dor-A826-finestra-combinazione-20261205'
$post=Join-Path $Project 'BKL046-30Dor-A826-scipost-ingressi-20261205'
$ref=Join-Path $Project 'BKL046-30Dor-A826-scipost-confronto-posa01-20261205'
$wheel=Join-Path $Local 'pycdlib-1.14.0-py2.py3-none-any.whl'
$grid=Join-Path $combined 'griglia-eso-verificata'
$binding=Join-Path $combined 'legame-quattro-pose-rigenerate.json'
$package=Join-Path $combined 'pacchetto-quattro-pose-rigenerate'
$seed=Join-Path $combined 'seed-quattro-pose-rigenerate'
$shipment=Join-Path $package 'consegna-combinazione.json'
$work=Join-Path $Local 'a826-combinazione-quattro-pose'
$archive=Join-Path $combined 'risultato-quattro-pose-rigenerate'
$outputDisk=Join-Path $package 'risultati-combine-8g.raw'
$pins=@{
  "$combined\lega-tabelle-combinazione.py"='71E47D77207F7D139B14E9DD03B222F46078C2E3083B312FD0E60B073647BF20'
  "$combined\prepara-ingressi-combinazione.py"='12B9632615AC0586B52A81436042F4C7D99AFADB13FFAD99A40DF56B78464FE8'
  "$combined\prepara-seed-combinazione.py"='E6455DEEE302147CE572B6F428E7B61B9D7CE119FFC903765116930EDE66B8C7'
  "$combined\avvia-combinazioni.ps1"='7FEE74D10295279039852367A2CC5AF1ADFF9B73EBE2F0D6D1AA159DFCA96C3D'
  "$combined\rileggi-combinazioni.py"='80507CF0B03A751666DC986B877421002234F1F751F9E78D6824823A7AEB6111'
  "$combined\attribuisci-contrasto-posa.py"='85C7525FB800BACCCE25B14A826C62668AC0C28982BF1063FB077B54656E3C85'
  "$grid\ricevuta-griglia.json"='454B768F2C71CFC9832BA82785A6F90C87FC3FB19E4F8EB9187A3996557E9A02'
  $wheel='A905827335F0066AF3FD416C5CF9B1F29DFFAF4D0914B714555213D1809F38D4'
}
function Get-Digest([string]$Path) { (Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant() }
function Require-Pin([string]$Path,[string]$Hash) {
    if((Get-Digest $Path) -ine $Hash){throw "Impronta inattesa: $Path"}
}
function Invoke-Python([string]$Script,[string[]]$Arguments) {
    Require-Pin $Script $pins[$Script]
    & $Python -I -S -B $Script @Arguments
    if($LASTEXITCODE -ne 0){throw "Comando interrotto: $Script"}
}
function Read-Comparison([string]$Path){
    if(!(Test-Path -LiteralPath $Path)){return $null}
    try {
        $item=Get-Content -Raw -LiteralPath $Path | ConvertFrom-Json -ErrorAction Stop
        if($item.archiveReceiptSha256){return $item}
    } catch [System.ArgumentException] { }
    return $null
}
foreach($entry in $pins.GetEnumerator()){Require-Pin $entry.Key $entry.Value}
$tags=@('01','02','03','04')
if($PlanOnly) {
    [ordered]@{status='PLAN_VALIDATED';orderedPoses=$tags;expectedCases=@('all','without1','without2','without3','without4');launchRequested=$false} | ConvertTo-Json -Compress
    return
}
$guard=[IO.File]::Open((Join-Path $Local 'a826-successor-combine.lock'),'OpenOrCreate','ReadWrite','None')
try {
    'MONITOR_COMBINAZIONE_A826_AVVIATO'
    $deadline=[datetime]::UtcNow.AddMinutes($WaitMinutes)
    for(;;) {
        $comparisons=@(foreach($tag in $tags){
            $candidate=Read-Comparison "$ref\riscontro-posa$tag-ridotta.json"
            if($null -ne $candidate){$candidate}
        })
        if($comparisons.Count -eq 4){break}
        if([datetime]::UtcNow -gt $deadline){'WAITING_FOR_FOUR_SCIPOST_RECEIPTS';return}
        Start-Sleep -Seconds 15
    }
    $arguments=@($Project,$Runtime,$binding)
    for($i=0;$i -lt 4;$i++){
        $tag=$tags[$i]
        $comparison=$comparisons[$i]
        $result=Join-Path $post "risultato-posa$tag"
        $seal=Join-Path $result 'riscontro-scipost.json'
        Require-Pin $seal $comparison.archiveReceiptSha256
        $data=Get-Content -Raw -LiteralPath $seal | ConvertFrom-Json
        if($data.stage -cne ($comparison.raw+'_pst') -or !$data.archiveContentVerified -or
           $data.verifiedInputIfus -ne 24 -or $data.counterDelta.oom_kill -ne 0){
            throw "Ricevuta scipost non valida per la posa $tag"
        }
        $arguments+=@('--pose',[string]($i+1),"$post\pacchetto-posa-$tag",$result)
    }
    if(!(Test-Path -LiteralPath $binding)) {
        Invoke-Python "$combined\lega-tabelle-combinazione.py" $arguments
    } else {
        $rehash=Join-Path $combined ("legame-rilettura-"+[guid]::NewGuid().ToString('N')+'.json')
        $arguments[2]=$rehash
        Invoke-Python "$combined\lega-tabelle-combinazione.py" $arguments
        Require-Pin $binding (Get-Digest $rehash)
    }
    $bindingHash=Get-Digest $binding
    if(!(Test-Path -LiteralPath $shipment)){
        Invoke-Python "$combined\prepara-ingressi-combinazione.py" @($Project,$Runtime,$binding,$bindingHash,$package)
    }
    $shipmentHash=Get-Digest $shipment
    if(!(Test-Path -LiteralPath "$seed\seed-verificato.json")){
        Invoke-Python "$combined\prepara-seed-combinazione.py" @($Project,$package,$shipmentHash,$wheel,$seed)
    }
    if(!(Test-Path -LiteralPath $archive)) {
        if(!(Test-Path -LiteralPath $work)) {
            $launcher=Join-Path $combined 'avvia-combinazioni.ps1'
            Require-Pin $launcher $pins[$launcher]
            & ([scriptblock]::Create([IO.File]::ReadAllText($launcher))) -Package $package -Binding $binding -Seed $seed -Work $work -Launch
        } elseif(Get-CimInstance Win32_Process -Filter "Name='qemu-system-x86_64.exe'" |
                 Where-Object { $_.CommandLine -like "*$work*" }) {
            throw 'Il guest delle combinazioni è ancora attivo. Attendere la sua uscita.'
        }
        Invoke-Python "$combined\rileggi-combinazioni.py" @($Project,$Runtime,"$work\serial.log",$outputDisk,
            $shipment,$shipmentHash,$grid,$archive)
    }
    $receipt=Join-Path $archive 'verifica-combinazioni.json'
    $evidence=Join-Path $archive 'attribuzione-OH-posa.json'
    if(!(Test-Path -LiteralPath $evidence)){
        Invoke-Python "$combined\attribuisci-contrasto-posa.py" @($Runtime,$grid,$archive,(Get-Digest $receipt),$evidence)
    }
    $result=Get-Content -Raw -LiteralPath $evidence | ConvertFrom-Json
    Require-Pin $receipt $result.archiveReceiptSha256
    'COMBINAZIONI_A826_LETTE_E_CONFRONTATE'
} finally {
    $guard.Dispose()
}
