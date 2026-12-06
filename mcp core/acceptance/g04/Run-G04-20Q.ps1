[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidateSet('offline','live','synthetic-live')][string]$Mode,
    [Parameter(Mandatory=$true)][string]$Output,
    [string]$BankProjectRoot,
    [string]$BankPython,
    [string]$ApprovalFile,
    [string]$EgressAttestation,
    [string]$RunId,
    [ValidateSet('YES','NO')][string]$OwnerEgressControlled = 'NO',
    [string]$HarnessPythonPath = 'python',
    [switch]$OpenOutput
)
$ErrorActionPreference = 'Stop'
$acceptance = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$repo = (Resolve-Path (Join-Path $acceptance '..\..')).Path
$runner = Join-Path $acceptance 'g04\g04_runner.py'
$plan = Join-Path $PSScriptRoot 'tourism_20q_plan.json'
$questions = Join-Path $PSScriptRoot 'questions.json'
$profile = Join-Path $acceptance 'profiles\tourism-0.2.8.json'
$contract = Join-Path $PSScriptRoot 'tourism-0.2.8-owner-contract.json'
if ($Mode -eq 'live') {
    foreach ($required in @($BankProjectRoot,$BankPython,$ApprovalFile,$EgressAttestation)) {
        if ([string]::IsNullOrWhiteSpace($required)) { throw 'Live mode requires bank paths, owner approval, and an egress attestation or explicit application-only exception.' }
    }
    foreach ($file in @($BankProjectRoot,$BankPython,$ApprovalFile,$EgressAttestation)) {
        if (-not (Test-Path -LiteralPath $file)) { throw "Required live input is missing: $file" }
    }
    $python = $BankPython
} else {
    $python = $HarnessPythonPath
}
$engineMode = if ($Mode -eq 'synthetic-live') { 'live' } else { $Mode }
$pythonArgs = @('-B',$runner,'--plan',$plan,'--questions',$questions,'--profile',$profile,
          '--contract',$contract,'--mode',$engineMode,'--output',$Output)
if ($Mode -eq 'synthetic-live') { $pythonArgs += '--synthetic-live-test' }
if ($Mode -eq 'live') {
    if ([string]::IsNullOrWhiteSpace($RunId)) { throw 'Live mode requires a fresh owner-approved RunId.' }
    $pythonArgs += @('--run-id',$RunId,'--bank-project-root',$BankProjectRoot,'--bank-python',$BankPython,
               '--approval-file',$ApprovalFile,'--egress-attestation',$EgressAttestation,
               '--owner-egress-controlled',$OwnerEgressControlled)
}
& $python @pythonArgs
if ($LASTEXITCODE -ne 0) { throw "G04 runner exited with code $LASTEXITCODE." }
$zip = Join-Path $Output 'evidence.zip'
if (-not (Test-Path -LiteralPath $zip)) { throw 'G04 runner did not produce evidence.zip.' }
if ($OpenOutput) { Start-Process explorer.exe -ArgumentList ('"' + (Resolve-Path -LiteralPath $zip).Path + '"') }
