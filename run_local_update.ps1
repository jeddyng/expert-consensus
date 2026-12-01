# Polite local residential-IP update & static site builder for Expert Consensus
param(
  [switch]$BuildOnly
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$env:MIN_DELAY_SECONDS = '4.0'
$env:CLARK_DELAY_SECONDS = '4.0'
$env:ESA_DELAY_SECONDS = '4.0'
$env:MAX_NEW_PER_RUN = '10'

# Detect a real Python 3 installation (ignoring the Windows Store stub)
$pyCmd = $null
foreach ($candidate in @('py', 'python3', 'python')) {
  $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
  if ($cmd -and $cmd.Source -notlike '*WindowsApps*') {
    $pyCmd = $candidate
    break
  }
}

if ($pyCmd) {
  if (-not $BuildOnly) {
    Write-Host "Running polite sequential scrapers via $pyCmd..." -ForegroundColor Cyan
    & $pyCmd run_scrapers.py --sources clark,fa,blw,trip,mesb,kof,esa
  }
  Write-Host "Rebuilding docs/index.html, docs/polls.json, and docs/quotes.json via $pyCmd..." -ForegroundColor Cyan
  & $pyCmd build_site.py
} else {
  Write-Host "Real Python 3 not found on PATH; rebuilding docs/ via build_site.js..." -ForegroundColor Yellow
  node build_site.js
}
