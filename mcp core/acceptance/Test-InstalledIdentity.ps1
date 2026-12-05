param([string]$AcceptanceRoot = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
. (Join-Path $AcceptanceRoot 'Validate-InstalledIdentity.ps1')
$tourism = 'shahab-tourism-public-mcp'
$core = 'shahab-mcp-core'
$expected = @{}
$expected[$tourism] = @{version='0.2.8';sha256=('a' * 64)}
$expected[$core] = @{version='0.2.3';sha256=('b' * 64)}
$tourismRow = @{name=$tourism;version='0.2.8';sha256=('a' * 64)}
$coreRow = @{name=$core;version='0.2.3';sha256=('b' * 64)}

function Assert-True([bool]$Condition, [string]$Message) {
  if (-not $Condition) { throw "ASSERTION_FAILED: $Message" }
}
function Assert-Rejected([string]$Label, [string]$Json, [hashtable]$ExpectedValues) {
  $rejected = $false
  try { [void](Test-InstalledDistributionIdentity -JsonText $Json -Expected $ExpectedValues) }
  catch { $rejected = $true }
  Assert-True $rejected "$Label must fail closed"
}
function To-Json([object]$Value) { return ConvertTo-Json -InputObject $Value -Depth 8 -Compress }

# The 5.1 regression: input is a single JSON string, not a pipeline of lines.
$reordered = To-Json @($coreRow, $tourismRow)
Assert-True (Test-InstalledDistributionIdentity -JsonText $reordered -Expected $expected) 'reordered two-distribution identity should pass'
Assert-Rejected 'zero records' '[]' $expected
Assert-Rejected 'one record' (To-Json @($tourismRow)) $expected
Assert-Rejected 'three records' (To-Json @($coreRow,$tourismRow,$tourismRow)) $expected
Assert-Rejected 'malformed JSON' '[{"name":' $expected
$missing = @{name=$core;version='0.2.3'}
Assert-Rejected 'missing sha256' (To-Json @($tourismRow,$missing)) $expected
$wrongVersion = @{name=$core;version='9.9.9';sha256=('b' * 64)}
Assert-Rejected 'wrong version' (To-Json @($tourismRow,$wrongVersion)) $expected
$wrongTourismHash = @{name=$tourism;version='0.2.8';sha256=('c' * 64)}
Assert-Rejected 'wrong Tourism hash' (To-Json @($coreRow,$wrongTourismHash)) $expected
$wrongCoreHash = @{name=$core;version='0.2.3';sha256=('d' * 64)}
Assert-Rejected 'wrong Core hash' (To-Json @($tourismRow,$wrongCoreHash)) $expected
$wrongName = @{name='unrelated-package';version='0.2.3';sha256=('b' * 64)}
Assert-Rejected 'distribution name mismatch' (To-Json @($tourismRow,$wrongName)) $expected
$duplicate = To-Json @($tourismRow,$tourismRow)
Assert-Rejected 'duplicate identity' $duplicate $expected
Write-Output "PowerShell=$($PSVersionTable.PSVersion.ToString()); identity cases=11; PASS"
