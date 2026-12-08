param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$p=Get-Content -Raw -LiteralPath (Join-Path $Root 'piano.json') | ConvertFrom-Json
$results=$p.requests | ForEach-Object -ThrottleLimit 6 -Parallel {
  $req=$_
  $target=Join-Path (Join-Path $using:Root 'fits') $req.file
  $attempts=@()
  foreach($url in $req.urls) {
    $http=curl.exe --fail --silent --max-time 25 --max-filesize 55000000 --write-out '%{http_code}' --output "$target.part" $url
    $exit=$LASTEXITCODE
    $attempts+=@{url=$url;http=$http;exit=$exit}
    if($exit -eq 0){
      [IO.File]::Move("$target.part",$target)
      [pscustomobject]@{ref=$req.ref;kind=$req.kind;file=$req.file;sha256=(Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant();bytes=(Get-Item -LiteralPath $target).Length;attempts=$attempts}
      return
    }
  }
  [pscustomobject]@{ref=$req.ref;kind=$req.kind;unavailable=$true;attempts=$attempts}
}
$out=Join-Path $Root 'acquisizione.json'
[IO.File]::WriteAllText($out,(ConvertTo-Json -InputObject @($results | Sort-Object ref,kind) -Depth 7),[Text.UTF8Encoding]::new($false))
$results | Sort-Object ref,kind | Format-Table ref,kind,unavailable,bytes