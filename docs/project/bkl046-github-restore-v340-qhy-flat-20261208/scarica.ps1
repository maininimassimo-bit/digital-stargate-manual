param([Parameter(Mandatory=$true)][string]$Destination)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
if(Test-Path -LiteralPath $root){throw 'Scegliere una destinazione assente'}
$null=New-Item -ItemType Directory -Path (Join-Path $root 'remoto') -Force
$site='maininimassimo-bit/digital-stargate-manual'
$plans=@(
    @{name='ledger'; commit='7a22323f11a6d13eb75c218884ccb134b4c83113'; folder='bkl046-rendiconto-v340'; files=@('README.md','consolida.py','fonti.json','osservazione.json','finali/conoscenza-v340.json','finali/rendiconto-v340.json')}
    @{name='flat'; commit='c6205b592a7881e50dc426891abd20a7fe9766e6'; folder='bkl046-asi2600mc-flat-variance-transfer-20261208'; files=@('README.md','misura.py','protocollo.json','riscontro.json','fonti/riscontro.json','fonti/tutti-gli-esiti.json')}
    @{name='qhy'; commit='1353b032d30709040582e6611e13282229151fb2'; folder='bkl046-qhy695a-fits-exposure-chronology-20261208'; files=@('README.md','estrai.py','collauda.py','fonti/estrai-v1.py','riscontro.json')}
)
function Save-Json($path,$objects){
    $json=ConvertTo-Json -InputObject $objects -Depth 14
    [IO.File]::WriteAllText($path,$json+[char]10,[Text.UTF8Encoding]::new($false))
}
function Read-RemoteObject($ref,$path,$target){
    $meta=gh api "repos/$site/contents/$($path)?ref=$ref" | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $meta.encoding -ne 'base64' -or
       $meta.path -cne $path -or $meta.type -ne 'file'){throw "Sorgente GitHub imprevista $path"}
    $data=[Convert]::FromBase64String($meta.content)
    if($data.Length -ne $meta.size){throw 'Lunghezza remota difforme'}
    $parent=Split-Path -Parent $target
    $null=New-Item -ItemType Directory -Path $parent -Force
    $handle=[IO.File]::Open($target,[IO.FileMode]::CreateNew)
    try { $handle.Write($data,0,$data.Length) } finally { $handle.Dispose() }
    [ordered]@{
        commit=$ref
        path=$path
        local=$target.Substring($root.Length+1).Replace('\','/')
        gitBlob=$meta.sha
        bytes=$meta.size
        sha256=(Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant()
    }
}
$records=@(foreach($plan in $plans){
    foreach($name in $plan.files){
        Read-RemoteObject $plan.commit "docs/project/$($plan.folder)/$name" (Join-Path $root "remoto/$($plan.name)/$name")
    }
})
$pins=Get-Content -LiteralPath (Join-Path $root 'remoto\ledger\fonti.json') -Raw | ConvertFrom-Json
$cached=@{}
foreach($r in $records){$cached[$r.commit+'|'+$r.path]=$r}
$dependencies=@(foreach($pin in $pins){
    $dest=Join-Path $root "remoto/ledger/fonti/$($pin.file)"
    $key=$pin.commit+'|'+$pin.path
    if($cached.ContainsKey($key)){
        $row=[ordered]@{}; foreach($field in $cached[$key].Keys){$row[$field]=$cached[$key][$field]}
        $row.local=$dest.Substring($root.Length+1).Replace('\','/')
        $null=New-Item -ItemType Directory -Path (Split-Path -Parent $dest) -Force
        Copy-Item -LiteralPath (Join-Path $root $cached[$key].local) -Destination $dest
    } else {
        $row=Read-RemoteObject $pin.commit $pin.path $dest
    }
    if($row.gitBlob -cne $pin.gitBlob -or $row.bytes -ne $pin.bytes -or $row.sha256 -cne $pin.sha256){
        throw "Vincolo sorgente rendiconto difforme $($pin.name)"
    }
    $row
})
Save-Json (Join-Path $root 'manifest.json') ($records+$dependencies)
($records+$dependencies).Count

