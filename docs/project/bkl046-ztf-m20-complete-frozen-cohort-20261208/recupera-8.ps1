param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$data=Join-Path $Root 'ingressi'
if((Get-FileHash -LiteralPath (Join-Path $data 'piano.json')).Hash -ne 'A7DEAA0E750FC32BE56B9669380765864E2FCB066ABE864EFA8A23903985D5CF'){throw 'Piano diverso'}
$requests=Get-Content -Raw -LiteralPath (Join-Path $data 'recupero-7.json') | ConvertFrom-Json | Where-Object unavailable
if(@($requests).Count -ne 2){throw 'Numero di prodotti residui diverso'}
$index=$requests | ForEach-Object -ThrottleLimit 4 -Parallel {
 $root=$using:data
 $ref=$_.ref
 $kind=$_.kind
 if($ref -notmatch '^\d{14}$' -or $kind -notin 'sciimg','mskimg'){throw 'Prodotto difforme'}
 $file="ztf_$($ref)_000282_zr_c11_o_q2_$kind.fits"
 $base="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/$($ref.Substring(0,4))/$($ref.Substring(4,4))/$($ref.Substring(8))/$file"
 $path=Join-Path $root $file
 $attempts=@()
 foreach($suffix in '?center=270.675,-22.9716666667&size=270arcsec&gzip=true','?center=270.675,-22.9716666667&size=270arcsec&gzip=false','?center=270.675,-22.9716666667&size=280arcsec&gzip=true','?center=270.675,-22.9716666667&size=320arcsec&gzip=false','?center=270.675,-22.9716666667&size=6arcmin&gzip=true'){
   $url=$base+$suffix
   $http=curl.exe --fail --silent --max-time 22 --max-filesize 45000000 --write-out '%{http_code}' --output "$path.part" $url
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
$manifest=Join-Path $data 'recupero-8.json'
if(Test-Path -LiteralPath $manifest){throw 'Manifest gia presente'}
[IO.File]::WriteAllText($manifest,(ConvertTo-Json -InputObject @($index | Sort-Object ref,kind) -Depth 6))
$index | Select-Object ref,kind,unavailable | Format-Table