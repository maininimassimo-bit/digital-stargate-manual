$ErrorActionPreference='Stop'
$root='O:\BKL046-MARS-ZTF-V9-Installatore-SCM-R3-v2-20261208'
$p=Join-Path $root 'Collauda-Firma-SCM.ps1'
$script=[ScriptBlock]::Create([IO.File]::ReadAllText($p))
$definitions=@($script.Ast.FindAll({
    param($ast)
    $ast -is [Management.Automation.Language.FunctionDefinitionAst] -and $ast.Name -eq 'InvokeNode'
},$true))
if($definitions.Count -ne 1){throw 'Invocazione Node non identificata'}
. ([ScriptBlock]::Create($definitions[0].Extent.Text))
$node='C:\Program Files\DSG-MARS-v12-Signer\node.exe'
$env:NODE_OPTIONS='--require missing-fixture-module'
try{
    $result=InvokeNode @('-p','String(Boolean(process.env.NODE_OPTIONS))')
    if($result.Trim() -cne 'false'){throw 'NODE_OPTIONS raggiunge il figlio'}
}finally{Remove-Item Env:\NODE_OPTIONS -ErrorAction SilentlyContinue}
[ordered]@{nodeOptionsRemoved=$true;scmChanged=$false} | ConvertTo-Json -Compress
