param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$p=Get-Content -Raw -LiteralPath (Join-Path $Root 'piano.json') | ConvertFrom-Json
if((Get-FileHash -LiteralPath (Join-Path $Root 'piano.json')).Hash -ne 'A7DEAA0E750FC32BE56B9669380765864E2FCB066ABE864EFA8A23903985D5CF'){throw 'Piano diverso'}
$requests=foreach($pair in (@($p.lunar)+@($p.controls))){
    foreach($side in @('earlier','later','bright','dark' | Where-Object {$pair.PSObject.Properties.Name -contains $_})){
        foreach($kind in 'sciimg','mskimg'){[pscustomobject]@{ref=$pair.$side.ref;kind=$kind}}
    }
}
$index=$requests | ForEach-Object -ThrottleLimit 6 -Parallel {
 $root=$using:Root
 $ref=$_.ref
 $kind=$_.kind
 $file="ztf_$($ref)_000282_zr_c11_o_q2_$kind.fits"
 $base="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/$($ref.Substring(0,4))/$($ref.Substring(4,4))/$($ref.Substring(8))/$file"
 $path=Join-Path $root $file
 $attempts=@()
 foreach($extra in '?center=270.675,-22.971667&size=3arcmin&gzip=false','?center=270.675,-22.971667&size=4arcmin&gzip=false','?center=270.675%2C-22.9716666667&size=0.1666667deg&gzip=false','?center=270.675,-22.9716666667&size=12arcmin&gzip=false','?center=270.67500%2C-22.971666667&size=15arcmin&gzip=true','?size=6arcmin&center=270.67500%2C-22.971666667&gzip=false'){
   $url=$base+$extra
   $http=curl.exe --fail --silent --max-time 12 --max-filesize 5000000 --write-out '%{http_code}' --output "$path.part" $url
   $exit=$LASTEXITCODE
   $attempts+=@{url=$url;http=$http;exit=$exit}
   if($exit -eq 0){
     [IO.File]::Move("$path.part",$path)
     [pscustomobject]@{ ref=$ref; kind=$kind; file=$file; url=$url; sha256=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant(); attempts=$attempts }
     return
   }
 }
 [pscustomobject]@{ ref=$ref; kind=$kind; unavailable=$true; attempts=$attempts }
}
$manifest=Join-Path $Root 'acquisizione.json'
if(Test-Path -LiteralPath $manifest){throw 'Manifest già presente'}
ConvertTo-Json -InputObject @($index | Sort-Object ref,kind) -Depth 6 | Set-Content -LiteralPath $manifest -Encoding utf8NoBOM
$index | Select-Object ref,kind,unavailable | Format-Table