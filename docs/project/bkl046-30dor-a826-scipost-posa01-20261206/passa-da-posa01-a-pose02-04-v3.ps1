param(
  [Parameter(Mandatory)][string]$Project,
  [Parameter(Mandatory)][string]$Python,
  [Parameter(Mandatory)][string]$Runtime,
  [Parameter(Mandatory)][string]$Local,
  [ValidateRange(1,180)][int]$WaitMinutes=180,
  [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$sky=Join-Path $Project 'BKL046-30Dor-A826-sof-cielo-20261205'
$post=Join-Path $Project 'BKL046-30Dor-A826-scipost-ingressi-20261205'
$science=Join-Path $Project 'BKL046-30Dor-A826-scibasic-quattro-pose-20261205'
$ref=Join-Path $Project 'BKL046-30Dor-A826-scipost-confronto-posa01-20261205'
$wheel=Join-Path $Local 'pycdlib-1.14.0-py2.py3-none-any.whl'
$ev=Join-Path $sky 'risultato-completo'
$archive=Join-Path $science 'base-scientifica'
$poses=@(
  @{number=2;prior='aba2da6d804ee3133bbcba82c2a97f01a0b769d2a28e592e44b62749e6470836'}
  @{number=3;prior='3ac8403c3501ea77d8f79e8d9d50ded2d40d32c5a518ad049354dd3f7dc277c0'}
  @{number=4;prior='fde1c234d23e41e67ce22ab35f0176377f0b63202d27b30bf8a166a4ea12a27f'}
)
$pins=@{
  "$sky\completo.json"='22D05101B513806F4E6CB0654519FF482BC85B5498A279B221DFD4AB030B1E87'
  "$science\ingressi-statici.json"='6A6BCB4E6172B19ED0C140C88A839D7571AE31EEDEB0C6AA93241FA9A09BD804'
  "$post\inventario.json"='1D3E5A75DDB2AD33289F9AF151DCBF79A4707A2A74E5D3964BF52D148CA5626C'
  "$post\lega-prodotti.py"='D0C0189F7BAD01E44FBA8CA244E3FFE480565DFBA16394C82E3CF4677051F831'
  "$post\prepara-trasferimento.py"='E4871F75CA8B374AE7582543166E9EFC292AE29820ACCB7E28DC1135B2F5068A'
  "$post\prepara-seed-scipost.py"='1F3F85BBD2398E940CCE525D6412BAC23D4DFF5DD10635C7A388EDDC96BF6856'
  "$post\avvia-scipost.ps1"='4F2886D0CF70A98E1FE0D57D59F0860B57E2ECEC5718B42C6A327DCBF0BD884B'
  "$post\rileggi-risultato-scipost-v2.py"='C2F2B9D0DF8627233A2D557EB6AA9D670E0E2B70632009D0D30533A2BC773D4A'
  "$ref\confronta-posa01-v2.py"='CCA24AE6EF1B6D5F6A8D731BA25D12AF91CA43E12E81E19626C12BCF97654A32'
  $wheel='A905827335F0066AF3FD416C5CF9B1F29DFFAF4D0914B714555213D1809F38D4'
}
function Require-Pin([string]$Path,[string]$Hash) {
    if((Get-FileHash -LiteralPath $Path).Hash -ine $Hash){throw "Impronta inattesa: $Path"}
}
function Invoke-Python([string]$Script,[string[]]$Arguments) {
    Require-Pin $Script $pins[$Script]
    & $Python -I -S -B $Script @Arguments
    if($LASTEXITCODE -ne 0){throw "Comando interrotto: $Script"}
}
function Assert-Comparison([string]$Tag) {
    $cmp=Get-Content -Raw -LiteralPath "$ref\riscontro-posa$Tag-ridotta.json" | ConvertFrom-Json
    $receipt=Join-Path $post "risultato-posa$Tag\riscontro-scipost.json"
    $acquired=Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
    Require-Pin $receipt $cmp.archiveReceiptSha256
    Require-Pin "$post\risultato-posa$Tag\DATACUBE_FINAL.fits" $cmp.candidateSha256
    if($acquired.stage -cne ($cmp.raw+'_pst') -or !$acquired.archiveContentVerified -or
       $acquired.verifiedInputIfus -ne 24 -or $acquired.counterDelta.oom_kill -ne 0){
        throw "Riscontro incompleto o pressione di memoria sulla posa $Tag"
    }
}
foreach($entry in $pins.GetEnumerator()){Require-Pin $entry.Key $entry.Value}
foreach($pose in $poses) {
    $tag='{0:00}' -f $pose.number
    Require-Pin "$post\riscontro-pose-selezione-reale-$tag.json" $pose.prior
}
if($PlanOnly) {
    [ordered]@{status='PLAN_VALIDATED';poses=@($poses.number);readOnly=$true;launchRequested=$false} | ConvertTo-Json -Compress
    return
}
$guard=[IO.File]::Open((Join-Path $Local 'a826-successor-poses-02-04.lock'),'OpenOrCreate','ReadWrite','None')
try {
    'MONITOR_POSE_02_04_AVVIATO'
    $deadline=[datetime]::UtcNow.AddMinutes($WaitMinutes)
    for(;;) {
        if(Test-Path -LiteralPath "$ref\riscontro-posa01-ridotta.json") {
            try {
                $first=Get-Content -Raw -LiteralPath "$ref\riscontro-posa01-ridotta.json" | ConvertFrom-Json -ErrorAction Stop
                if($first.archiveReceiptSha256){break}
            } catch [System.ArgumentException] { }
        }
        if([datetime]::UtcNow -gt $deadline){'WAITING_FOR_FIRST_SCIPOST';return}
        Start-Sleep -Seconds 15
    }
    Assert-Comparison '01'
    $facts=Get-Content -LiteralPath "$ev\verifica-cielo.json" -Raw|ConvertFrom-Json
    $comparison=Get-Content -LiteralPath "$sky\confronto-log-completo.json" -Raw|ConvertFrom-Json
    if(!$facts.readyForControlledDownstreamComparison -or $facts.fitState -cne 'CONVERGED_IN_RECIPE_LOG' -or
       $comparison.execution.fitState -cne 'CONVERGED_IN_RECIPE_LOG' -or $comparison.executedIfus -ne 24) {
        throw 'Il risultato del cielo non soddisfa i requisiti per scipost.'
    }
    foreach($pose in $poses) {
        $tag='{0:00}' -f $pose.number
        $result=Join-Path $post "risultato-posa$tag"
        $report=Join-Path $ref "riscontro-posa$tag-ridotta.json"
        if(Test-Path -LiteralPath $report){Assert-Comparison $tag;continue}
        $binding=Join-Path $post "posa-$tag-associata-cielo.json"
        $package=Join-Path $post "pacchetto-posa-$tag"
        $work=Join-Path $Local "a826-scipost-pose$tag"
        if(!(Test-Path -LiteralPath $binding)) {
            Invoke-Python "$post\lega-prodotti.py" @($Runtime,$binding,'lot',"$post\inventario.json","$science\ingressi-statici.json",
                $archive,'--pose',[string]$pose.number,'--prior-pose-report',"$post\riscontro-pose-selezione-reale-$tag.json",
                $pose.prior,'--sky',$ev,'--sky-manifest',"$sky\completo.json")
        }
        if(!(Test-Path -LiteralPath "$package\consegna.json")) {
            Invoke-Python "$post\prepara-trasferimento.py" @($Project,"$post\inventario.json",$binding,$archive,$ev,[string]$pose.number,$package)
        }
        if(!(Test-Path -LiteralPath "$package\seed-verificato.json")) {
            Invoke-Python "$post\prepara-seed-scipost.py" @($package,$post,$wheel)
        }
        if(!(Test-Path -LiteralPath $result)){
            if(!(Test-Path -LiteralPath $work)) {
                $capacityDeadline=[datetime]::UtcNow.AddMinutes(15)
                for(;;) {
                    $mem=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
                    $freeCommit=[long]$mem.CommitLimit-[long]$mem.CommittedBytes
                    if($mem.AvailableBytes -ge 6GB -and $freeCommit -ge (5120MB+1536MB) -and
                       (Get-PSDrive U).Free -ge 120GB -and (Get-PSDrive C).Free -ge 2GB){break}
                    if([datetime]::UtcNow -gt $capacityDeadline){throw "Margine insufficiente per posa $tag"}
                    Start-Sleep -Seconds 15
                }
                $launcher=Join-Path $post 'avvia-scipost.ps1'
                Require-Pin $launcher $pins[$launcher]
                & ([scriptblock]::Create([IO.File]::ReadAllText($launcher))) -Package $package -Binding $binding -Work $work -Launch
            } else {
                if(Get-CimInstance Win32_Process -Filter "Name='qemu-system-x86_64.exe'" |
                  Where-Object { $_.CommandLine -like "*$work*" }) {
                    throw "Guest della posa $tag ancora attivo. Attendere la sua uscita."
                }
            }
            Invoke-Python "$post\rileggi-risultato-scipost-v2.py" @("$work\serial.log","$package\risultati-scipost-32g.raw",
                "$package\consegna.json",$Runtime,$Project,$result)
        }
        Invoke-Python "$ref\confronta-posa01-v2.py" @($Project,$Runtime,$report,'--pose',[string]$pose.number,'--archive',$result)
        Assert-Comparison $tag
    }
    'SCIPOST_POSE_02_04_VERIFICATE'
} finally {
    $guard.Dispose()
}
