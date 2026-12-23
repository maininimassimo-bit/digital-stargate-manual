# Run from repository root with a new scratch directory outside the repository.
param([Parameter(Mandatory)][string]$Lab)
$ErrorActionPreference='Stop'
$repo=(Get-Location).Path
$labRoot=(New-Item -ItemType Directory -Path $Lab -ErrorAction Stop).FullName
$sid='2026-08-31_2026-09-01'
. (Join-Path $repo 'scripts/reporting/Common.ps1')
$check=Join-Path $repo '.github/scripts/validate-session-promotion.ps1'
$results=foreach($mode in 'existing','separate'){
    $base=Join-Path $labRoot $mode
    $root=Join-Path $base "data/sessions/2026/08/$sid"
    foreach($d in 'raw/nina','raw/phd2','raw/weather','raw/sqm','normalized','report'){
        $dir=New-Item -ItemType Directory -Path (Join-Path $root $d) -Force
        if($d.StartsWith('raw/')){Set-Content -LiteralPath (Join-Path $dir.FullName 'sample.txt') -Value 'test'}
    }
    $metric=Join-Path $root 'normalized/session-metrics.json'
    $raw=Join-Path $root 'raw/nina/sample.txt'
    $opts=@{SessionRoot=$root;SessionId=$sid;SessionStart=[datetime]'2026-08-31T19:00';SessionEnd=[datetime]'2026-09-01T06:00';Config=@{ObservatoryName='Synthetic';TimeZoneId='Europe/Rome'}}
    foreach($phase in 'clean','rerun','refresh','raw_changed','report'){
        switch($phase){
            'clean' {Write-SessionManifest @opts}
            'rerun' {
                if($mode -eq 'existing'){Set-Content -LiteralPath $metric -Value '{"v":1}'}
                Write-SessionManifest @opts
                if($mode -eq 'separate'){Set-Content -LiteralPath $metric -Value '{"v":1}'}
            }
            'refresh' {Set-Content -LiteralPath $metric -Value '{"v":2}'}
            'raw_changed' {Set-Content -LiteralPath $metric -Value '{"v":1}'; Set-Content -LiteralPath $raw -Value 'edit'}
            'report' {
                Set-Content -LiteralPath $raw -Value 'test'
                # Separate fixture to isolate the report path from derived metrics.
                $base=Join-Path $labRoot "$mode-report"
                $root=Join-Path $base "data/sessions/2026/08/$sid"
                $opts.SessionRoot=$root
                New-Item -ItemType Directory -Path (Join-Path $root 'report') -Force | Out-Null
                Copy-Item -LiteralPath (Join-Path $labRoot "$mode/data/sessions/2026/08/$sid/raw") -Destination $root -Recurse
                Set-Content -LiteralPath (Join-Path $root "report/Report_Sessione_$sid.pdf") -Value 'synthetic path fixture only'
                Write-SessionManifest @opts
            }
        }
        try{$validation=(& $check -SessionId $sid -Root $root -SkipScope -SkipAncestry).Status}
        catch{if($_.Exception.Message -notlike 'Manifest SHA-256 mismatch:*'){throw};$validation=$_.Exception.Message.Replace('\','/')}
        $json=node --input-type=module -e "import {projectSessionPackage as f} from './.github/scripts/session-package-transfer.mjs';console.log(JSON.stringify(await f(process.argv[1],process.argv[2])))" $base $sid
        if($LASTEXITCODE){throw 'Node failed'}
        $rec=$json|ConvertFrom-Json
        $expected='PASS'
        $state='VERIFIED'
        $count=4
        $verified=4
        if($phase -eq 'raw_changed'){
            $expected='Manifest SHA-256 mismatch: raw/nina/sample.txt'
            $state='INCOMPLETE'
            $verified=3
        }
        if($phase -eq 'report' -or ($mode -eq 'existing' -and $phase -ne 'clean')){
            $state='INVALID'
            $count=5
            $verified=0
            if($phase -eq 'refresh'){$expected='Manifest SHA-256 mismatch: normalized/session-metrics.json'}
        }
        if($validation -ne $expected -or $rec.state -ne $state -or $rec.fileCount -ne $count -or $rec.verifiedFileCount -ne $verified){
            throw "Unexpected result for $mode/$phase - $validation $json"
        }
        [pscustomobject]@{mode=$mode;phase=$phase;validation=$validation;state=$rec.state;files=$rec.fileCount;verified=$rec.verifiedFileCount}
    }
}
$results|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $labRoot 'results.json') -Encoding UTF8
$results|Format-Table -AutoSize
