$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$script=Join-Path $PSScriptRoot 'installa-controllo-v13-firmato.ps1'
$stage='U:\coordinatore-r4-bkl046\BKL046-MARS-v13-staging-console-20261203\staging\BKL046-MARS-roundtrip-qualifica-runtime-v10'
$fixtures=node (Join-Path $PSScriptRoot 'genera-fixture.cjs') $stage
if($LASTEXITCODE){throw 'Test setup failed'}
$env:NODE_OPTIONS='--not-a-real-node-option'
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$before=(Get-FileHash -LiteralPath (Join-Path $state 'active.json')).Hash
if($before -cne 'DD924326222921E870FF0D2DFEB41D82F353358127F3F5000EA76C7ED24107A9'){throw 'Reservation SHA-256 differs'}
$cases=@(foreach($raw in $fixtures){
    $f=$raw|ConvertFrom-Json
    $args=@{Source=$f.folder; ManifestSha256=$f.publicationPin; TrustedTrustSha256=$f.trustPin}
    if($f.label -eq 'valid'){
        $report=(& $script @args -Mode InspectFixture)|ConvertFrom-Json
        if($report.sequence -ne $f.sequence -or $report.signaturesVerified -ne 4 -or $report.installed){throw 'Unexpected inspection'}
        try { & $script @args -Mode Install; throw 'Install accepted the fixture' }
        catch {if($_.Exception.Message -cne 'MARS_CONTROL_SCOPE'){throw}}
        [ordered]@{sequence=$f.sequence; case=$f.label; signatures=$report.signaturesVerified; installRefused=$true}
    }else{
        try { & $script @args -Mode InspectFixture; throw 'Accepted a wrong signing key' }
        catch {if($_.Exception.Message -cne 'MARS_CONTROL_SIGNATURE_VERIFICATION_FAILED'){throw}}
        [ordered]@{sequence=$f.sequence; case=$f.label; refused=$true; repinnedPublication=$true}
    }
    if($env:NODE_OPTIONS -cne '--not-a-real-node-option'){throw 'Node environment not restored'}
})
$after=(Get-FileHash -LiteralPath (Join-Path $state 'active.json')).Hash
if($before -cne $after){throw 'R4 state changed during the test'}
$protected=Test-Path -LiteralPath 'C:\Program Files\DSG-MARS-UI-control-v13'
if($protected){throw 'Protected target exists'}
[ordered]@{edition=$PSVersionTable.PSEdition;version=$PSVersionTable.PSVersion.ToString();cases=$cases;
    scopedNodeEnvironmentRestored=$true;activeSha256=$after;installationPerformed=$false;admissionRequested=$false}|ConvertTo-Json -Depth 6