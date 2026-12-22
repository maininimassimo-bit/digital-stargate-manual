param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$p=Get-Content -Raw -LiteralPath (Join-Path $Root 'piano.json') | ConvertFrom-Json
if((Get-FileHash -LiteralPath (Join-Path $Root 'piano.json')).Hash -ne '956467FBBE1A1AC94C7BB020037B52C66C4C3D1E3A5883A2903DF2651570329F'){throw 'Piano diverso'}
$requests=Get-Content -Raw -LiteralPath (Join-Path $Root 'recupero.json') | ConvertFrom-Json | Where-Object unavailable
$index=$requests | ForEach-Object -ThrottleLimit 5 -Parallel {
 $root=$using:Root
 $ref=$_.ref
 $kind=$_.kind
 $file="ztf_$($ref)_000282_zr_c11_o_q2_$kind.fits"
 $base="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/$($ref.Substring(0,4))/$($ref.Substring(4,4))/$($ref.Substring(8))/$file"
 $path=Join-Path $root $file
 $attempts=@()
 foreach($extra in '?center=270.675,-22.971667&size=2.8arcmin&gzip=false','?center=270.675,-22.971667&size=3.5arcmin&gzip=false','?center=270.675,-22.9716666667&size=8arcmin&gzip=false','?center=270.675,-22.9716666667&size=9arcmin&gzip=false','?center=270.675,-22.9716666667&size=12arcmin&gzip=true','?center=270.675,-22.9716666667&size=14arcmin&gzip=true','?center=270.675,-22.9716666667&size=18arcmin&gzip=true','?center=270.675,-22.9716666667&size=24arcmin&gzip=true','?center=270.675,-22.9716666667&size=35arcmin&gzip=true','?center=270.675,-22.9716666667&size=43arcmin&gzip=true','?center=270.675,-22.9716666667&size=41arcmin&gzip=false'){
   $url=$base+$extra
   $http=curl.exe --fail --silent --max-time 12 --max-filesize 24000000 --write-out '%{http_code}' --output "$path.part" $url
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
$manifest=Join-Path $Root 'recupero-2.json'
if(Test-Path -LiteralPath $manifest){throw 'Manifest già presente'}
ConvertTo-Json -InputObject @($index | Sort-Object ref,kind) -Depth 6 | Set-Content -LiteralPath $manifest -Encoding utf8NoBOM
$index | Select-Object ref,kind,unavailable | Format-Table