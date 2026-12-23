#!/usr/bin/env node
/**
 * Build the static Expert Consensus site from polls_data.json (Node.js parity builder).
 * Reads PANEL_COHORTS / PANEL_SOURCE_TYPES / HTML_TEMPLATE from build_site.py so there is a single source of truth.
 */

const fs = require('fs');
const path = require('path');

const REPO = __dirname;
const DATA_FILE = path.join(REPO, 'polls_data.json');
const PY_BUILD = path.join(REPO, 'build_site.py');
const OUT_DIR = path.join(REPO, 'docs');

const pySrc = fs.readFileSync(PY_BUILD, 'utf8');

function extractPyDict(name) {
  const rx = new RegExp(`${name}\\s*=\\s*(\\{[\\s\\S]*?\\n\\})`);
  const m = pySrc.match(rx);
  if (!m) throw new Error('Could not extract ' + name + ' from build_site.py');
  return new Function('return ' + m[1])();
}

const PANEL_COHORTS = extractPyDict('PANEL_COHORTS');
const PANEL_SOURCE_TYPES = extractPyDict('PANEL_SOURCE_TYPES');

const tplStart = pySrc.indexOf("HTML_TEMPLATE = r'''<!DOCTYPE html>");
const tplEnd = pySrc.lastIndexOf("</html>'''");
if (tplStart === -1 || tplEnd === -1) throw new Error('Could not locate HTML_TEMPLATE in build_site.py');
const HTML_TEMPLATE = pySrc.slice(tplStart + "HTML_TEMPLATE = r'''".length, tplEnd + '</html>'.length);

function slugify(d) {
  const base = ((d.panel || '') + '-' + (d.title || '')).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return base || 'poll';
}

function computeMaj(c) {
  if (!c || !c.total) return 'N/A';
  const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
  if (active <= 0) return 'N/A';
  const ag = 100 * ((c.sa || 0) + (c.a || 0)) / active;
  const dg = 100 * ((c.sd || 0) + (c.d || 0)) / active;
  const u = 100 * (c.u || 0) / active;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  if (u >= 40 && u > ag && u > dg) return 'Uncertain';
  return 'Mixed';
}

function computeProvisoMaj(p) {
  if (!p) return 'Mixed';
  if (p.maj) return p.maj;
  const ag = (p.p_a || 0) + (p.p_ap || 0);
  const dg = p.p_d || 0;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  return 'Mixed';
}

function dateSortKey(dateStr) {
  if (!dateStr) return 0;
  const t = new Date(dateStr).getTime();
  return isNaN(t) ? 0 : t;
}

function safeInlineJson(obj) {
  return JSON.stringify(obj).replace(/<\//g, '<\\/');
}

const data = JSON.parse(fs.readFileSync(DATA_FILE, 'utf8'));

for (const s of data) {
  for (const q of s.questions || []) delete q.votes;
  if (!s.topic) delete s.topic;
  if (!s.panel) s.panel = 'US';
  if (!s.discipline) s.discipline = 'Economics';
  if (!s.source) s.source = (s.url || '').includes('kentclarkcenter.org') ? 'Clark Center' : 'Partner Panel';
  if (!s.cohort) s.cohort = PANEL_COHORTS[s.panel] || 'experts';
  if (!s.sourceType) s.sourceType = PANEL_SOURCE_TYPES[s.panel] || 'academic';
}

data.sort((a, b) => dateSortKey(b.date) - dateSortKey(a.date));

const usedSlugs = new Set();
const quotesMap = {};
let totalQuestions = 0;
let totalQuotes = 0;
let quotesSurveyCount = 0;
const disciplineCounts = {};
const allPanelCounts = {};
const panelCountsByDiscipline = {};

for (const s of data) {
  const base = slugify(s);
  let sl = base;
  let k = 2;
  while (usedSlugs.has(sl)) sl = `${base}-${k++}`;
  usedSlugs.add(sl);
  s._slug = sl;

  const disc = s.discipline || 'Economics';
  const panel = s.panel;
  disciplineCounts[disc] = (disciplineCounts[disc] || 0) + 1;
  allPanelCounts[panel] = (allPanelCounts[panel] || 0) + 1;
  if (!panelCountsByDiscipline[disc]) panelCountsByDiscipline[disc] = {};
  panelCountsByDiscipline[disc][panel] = (panelCountsByDiscipline[disc][panel] || 0) + 1;

  let hasSurveyQuotes = false;
  (s.questions || []).forEach((q, qIdx) => {
    totalQuestions++;
    if (q.consensus) q.consensus.maj = computeMaj(q.consensus);
    if (q.proviso) q.proviso.maj = computeProvisoMaj(q.proviso);
    const qList = Array.isArray(q.quotes) ? q.quotes : [];
    delete q.quotes;
    if (qList.length > 0) {
      q.qc = qList.length;
      quotesMap[`${sl}-${qIdx}`] = qList;
      totalQuotes += qList.length;
      hasSurveyQuotes = true;
    } else {
      delete q.qc;
    }
  });
  if (hasSurveyQuotes) quotesSurveyCount++;
}

const meta = {
  totalSurveys: data.length,
  totalQuestions,
  totalQuotes,
  quotesSurveyCount,
  distinctPanels: Object.keys(allPanelCounts).length,
  distinctDisciplines: Object.keys(disciplineCounts).length,
  buildTs: Math.floor(Date.now() / 1000),
  disciplineCounts,
  allPanelCounts,
  panelCountsByDiscipline,
};

let html = HTML_TEMPLATE;
html = html.replace('__ARCHIVE_META_JSON__', safeInlineJson(meta));
html = html.replace('__INITIAL_POLLS_JSON__', safeInlineJson(data.slice(0, 30)));
html = html.replace('__PANEL_COHORTS_JSON__', safeInlineJson(PANEL_COHORTS));
html = html.replace('__PANEL_SOURCE_TYPES_JSON__', safeInlineJson(PANEL_SOURCE_TYPES));

fs.mkdirSync(OUT_DIR, { recursive: true });
const pollsJson = JSON.stringify(data);
const quotesJson = JSON.stringify(quotesMap);
fs.writeFileSync(path.join(OUT_DIR, 'polls.json'), pollsJson, 'utf8');
fs.writeFileSync(path.join(OUT_DIR, 'quotes.json'), quotesJson, 'utf8');
fs.writeFileSync(path.join(OUT_DIR, 'index.html'), html, 'utf8');

console.log(
  `Built docs/index.html (${html.length} bytes), docs/polls.json (${pollsJson.length} bytes, ${data.length} surveys), and docs/quotes.json (${quotesJson.length} bytes, ${totalQuotes} quotes)`
);
