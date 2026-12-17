param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$p=Get-Content -Raw -LiteralPath (Join-Path $Root 'piano.json') | ConvertFrom-Json
if((Get-FileHash -LiteralPath (Join-Path $Root 'piano.json')).Hash -ne 'A7DEAA0E750FC32BE56B9669380765864E2FCB066ABE864EFA8A23903985D5CF'){throw 'Piano diverso'}
$requests=Get-Content -Raw -LiteralPath (Join-Path $Root 'recupero-2.json') | ConvertFrom-Json | Where-Object unavailable
$index=$requests | ForEach-Object -ThrottleLimit 6 -Parallel {
 $root=$using:Root
 if($_.ref -notmatch '^\d{14}$' -or $_.kind -notin 'sciimg','mskimg'){throw 'Prodotto difforme'}
 $ref=$_.ref
 $kind=$_.kind
 $file="ztf_$($ref)_000282_zr_c11_o_q2_$kind.fits"
 $base="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/$($ref.Substring(0,4))/$($ref.Substring(4,4))/$($ref.Substring(8))/$file"
 $path=Join-Path $root $file
 $attempts=@()
 foreach($extra in '?center=270.675,-22.9716666667&size=180arcsec&gzip=false','?center=270.6750,-22.97166667&size=240arcsec&gzip=false','?center=270.675,-22.9716666667&size=180arcsec&gzip=true','?size=6arcmin&gzip=false&center=270.675%2C-22.9716666667','?center=270.675,-22.9716666667&size=11arcmin&gzip=true','?center=270.675,-22.9716666667&size=30arcmin&gzip=true',''){
   $url=$base+$extra
   $http=curl.exe --fail --silent --max-time 12 --max-filesize 45000000 --write-out '%{http_code}' --output "$path.part" $url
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
$manifest=Join-Path $Root 'recupero-3.json'
if(Test-Path -LiteralPath $manifest){throw 'Manifest già presente'}
ConvertTo-Json -InputObject @($index | Sort-Object ref,kind) -Depth 6 | Set-Content -LiteralPath $manifest -Encoding utf8NoBOM
$index | Select-Object ref,kind,unavailable | Format-Table