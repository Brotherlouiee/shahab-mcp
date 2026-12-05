function Test-InstalledDistributionIdentity {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory=$true)][AllowEmptyString()][string]$JsonText,
    [Parameter(Mandatory=$true)][hashtable]$Expected
  )
  try {
    $parsed = ConvertFrom-Json -InputObject $JsonText -ErrorAction Stop
  } catch {
    throw "INSTALLED_IDENTITY_INVALID_JSON: $($_.Exception.Message)"
  }
  if ($null -eq $parsed) { throw 'INSTALLED_IDENTITY_EMPTY' }
  $rows = @($parsed)
  if ($rows.Count -ne 2) { throw "INSTALLED_IDENTITY_EXPECTED_TWO_DISTRIBUTIONS: observed=$($rows.Count)" }

  $byName = @{}
  foreach ($row in $rows) {
    if ($null -eq $row -or -not $row.name -or -not $row.version -or -not $row.sha256) {
      throw 'INSTALLED_IDENTITY_REQUIRED_FIELD_MISSING'
    }
    $key = ([string]$row.name).Trim().ToLowerInvariant()
    if ($byName.ContainsKey($key)) { throw "INSTALLED_IDENTITY_DUPLICATE_DISTRIBUTION: $key" }
    $byName[$key] = $row
  }

  foreach ($name in @($Expected.Keys)) {
    $key = ([string]$name).Trim().ToLowerInvariant()
    if (-not $byName.ContainsKey($key)) { throw "INSTALLED_IDENTITY_DISTRIBUTION_MISSING: $name" }
    $actual = $byName[$key]
    $wanted = $Expected[$name]
    if ([string]$actual.version -cne [string]$wanted.version) {
      throw "INSTALLED_IDENTITY_VERSION_MISMATCH: $name expected=$($wanted.version) observed=$($actual.version)"
    }
    if (([string]$actual.sha256).ToLowerInvariant() -cne ([string]$wanted.sha256).ToLowerInvariant()) {
      throw "INSTALLED_IDENTITY_SHA256_MISMATCH: $name expected=$($wanted.sha256) observed=$($actual.sha256)"
    }
  }
  if ($byName.Count -ne $Expected.Count) { throw 'INSTALLED_IDENTITY_UNEXPECTED_DISTRIBUTION' }
  return $true
}
