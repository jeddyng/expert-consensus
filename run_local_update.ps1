# Polite local residential-IP update & static site builder for Expert Consensus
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
  Write-Host "Running polite sequential scrapers via $pyCmd..." -ForegroundColor Cyan
  & $pyCmd run_scrapers.py --sources clark,fa,blw,trip,mesb,kof,esa
  Write-Host "Rebuilding docs/index.html and docs/polls.json..." -ForegroundColor Cyan
  & $pyCmd build_site.py
} else {
  Write-Host "Real Python 3 not found on PATH; rebuilding docs/index.html and docs/polls.json via Node.js..." -ForegroundColor Yellow
  @'
const fs = require('fs');
const data = JSON.parse(fs.readFileSync('polls_data.json', 'utf8'));
for (const s of data) {
  for (const q of s.questions || []) delete q.votes;
  if (!s.topic) delete s.topic;
  if (!s.panel) s.panel = 'US';
  if (!s.discipline) s.discipline = 'Economics';
  if (!s.source) s.source = (s.url || '').includes('kentclarkcenter.org') ? 'Clark Center' : 'Partner Panel';
}
const pySrc = fs.readFileSync('build_site.py', 'utf8');
const sIdx = pySrc.indexOf("return r'''<!DOCTYPE html>");
const eIdx = pySrc.lastIndexOf("</html>'''");
const html = pySrc.slice(sIdx + "return r'''".length, eIdx + '</html>'.length);
fs.mkdirSync('docs', { recursive: true });
fs.writeFileSync('docs/polls.json', JSON.stringify(data), 'utf8');
fs.writeFileSync('docs/index.html', html, 'utf8');
console.log('Rebuilt docs/index.html and docs/polls.json (' + data.length + ' surveys)');
'@ | node -
}
