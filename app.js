'use strict';
(() => {
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const fmt = (x, signed = false) => x == null ? '—' : (x < 0 ? '−' : signed && x > 0 ? '+' : '') + Math.abs(x).toLocaleString('en-CA');
const change = x => fmt(x, true);
const bn = x => '$' + (x / 1000).toFixed(3) + ' billion';
const cell = v => '<td>' + v + '</td>';
const line = (l, v, c = '') => '<div class="' + c + '"><dt>' + l + '</dt><dd>' + v + '</dd></div>';
const opt = (el, l, v) => el.add(new Option(l, v));
const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]/gu, '');
const iq = q => q.slice(0, 4) + ' ' + q.slice(4);
function tokensOf(s) {
 const tokens = s.trim().split(/\s+/).map(norm).filter(Boolean);
 for (let i = tokens.length - 1; i > 0; i--) if (tokens[i].length === 1) tokens[i - 1] += tokens.splice(i, 1)[0];
 return tokens;
}
function csv(name, rows) {
 const data = rows.map(row => row.map(v => v == null ? '' : typeof v === 'number' ? v : '"' + String(v).replaceAll('"', '""') + '"').join(',')).join('\r\n') + '\r\n';
 const a = document.createElement('a');
 a.href = URL.createObjectURL(new Blob(['\uFEFF' + data], {type: 'text/csv;charset=utf-8'}));
 a.download = name + '.csv';
 document.body.append(a); a.click(); a.remove();
 setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function statusPill(st) {
 if (!st) return '<span class="pill st-muted">In financial reports</span>';
 const cls = st === 'Construction started' ? 'st-active' : st === 'Completed' ? 'st-done' : st === 'Proposed' ? 'st-prop' : 'st-hold';
 return '<span class="pill ' + cls + '">' + esc(st) + '</span>';
}
function fundingText(flags) {
 const names = ['Provincial', 'Federal', 'Municipal', 'Other public'].filter((_, i) => flags[i + 1] === 1);
 return names.join(', ') || (flags[0] === 1 ? 'Public' : flags[0] === 0 ? 'No public flag' : 'Not reported');
}
function mpiCategoryGroup(c) {
 if (!c) return 'Not classified';
 const s = c.replace('Residential Commercial', 'Residential/Commercial');
 if (['Residential/Commercial', 'Utilities (incl sewage treatment)', 'Public Services', 'Transportation & Warehousing', 'Mining & Oil & Gas Extraction', 'Manufacturing', 'Other Services'].includes(s)) return s;
 const lc = s.toLowerCase();
 if (['utilities', 'sewage', 'waste treatment', 'water,'].some(k => lc.includes(k))) return 'Utilities (incl sewage treatment)';
 if (['educational', 'health care', 'correctional', 'public administration', 'information services', 'transportation/education'].some(k => lc.includes(k))) return 'Public Services';
 if (['pipeline', 'port', 'harbour', 'warehousing', 'transportation', 'compressor station'].some(k => lc.includes(k))) return 'Transportation & Warehousing';
 if (['mining', 'oil', 'gas processing', 'carbon capture'].some(k => lc.includes(k))) return 'Mining & Oil & Gas Extraction';
 if (lc.includes('manufacturing')) return 'Manufacturing';
 if (['residential', 'commercial', 'retail', 'accommodation', 'resort', 'housing'].some(k => lc.includes(k))) return 'Residential/Commercial';
 return 'Other Services';
}
function entryFundingSummary(e) {
 const parts = [];
 if (e.sources !== 'inventory') parts.push('Provincial capital ledger');
 if (e.is_provincial && e.sources === 'inventory') parts.push('Provincial');
 if (e.is_federal) parts.push('Federal');
 if (e.is_municipal) parts.push('Municipal');
 if (!parts.length) return e.is_public ? 'Public (level unspecified)' : e.hasFundingData ? 'No public funding flagged' : 'Funding not reported';
 return parts.join(' · ');
}

const fields = ['Cost to date', 'Remaining estimate', 'Anticipated total', 'Internal / borrowing', 'P3 liability', 'Federal', 'Other'];
const sources = ledger.reports.map(([q, title, date, cut, url, totals, pages], i) => {
 const year = q.slice(1, 5);
 const label = q[0] === 'Y' ? year + ' review' : q[0] === 'B' ? 'Budget ' + year : q[0] === 'U' ? 'Sept 2017 update' : title.startsWith('Fall') ? 'Fall ' + year : year + (q.length === 6 ? ' Q2' : ' Q1');
 return {q, i, label, date, cut, url, title, totals, pages, byId: new Map()};
});
const older = inventory.earlierReports.map(([q,title,date,cut,url,totals,pages], index) => {
 const year = q.slice(1,5);
 const label = q[0] === 'Y' ? year + ' review' : q[0] === 'Q' ? year + (q.endsWith('B') ? ' Q2' : ' Q1') : title;
 return {q, i:index-inventory.earlierReports.length, label, date, cut, url, title, totals, pages, byId:new Map()};
});
const allSources = [...older, ...sources];
const report = new Map(allSources.map(s => [s.q, s]));
const projects = new Map();
for (const [q, id, name, raw, sector, page, finish, ...amt] of [...inventory.earlierRows, ...ledger.observations]) {
 const s = report.get(q);
 const r = {s, id, name, raw, sector, page, finish, amt:amt.slice(0,7), approved:amt[7], share:amt[8]};
 s.byId.set(id, r);
 if (!projects.has(id)) projects.set(id, {name, id, rows: []});
 projects.get(id).rows.push(r);
}
const alpha = [...projects.values()].sort((a, b) => a.name.localeCompare(b.name, 'en-CA'));
const pdf = (s, n, l) => '<a href="' + esc(s.url) + '#page=' + n + '" target="_blank" rel="noreferrer">' + esc(l) + '</a>';
const proj = (id, l) => '<a href="#' + id + '">' + esc(l) + '</a>';

// Inventory indexing
const issues = new Map(inventory.issues.map(([q, cut, sheet, n, p, v, sha, url]) => [q, {
 q, cut, sheet, n, p, v, url, source: allSources.find(s => s.cut === cut && s.q !== 'U2013')
}]));
const histories = new Map(), fiscalLinks = new Map(), mpiLinks = new Map();
for (const [id, label, key, name, type, note] of inventory.links) {
 const link = {id, label, key, name, type, note};
 for (const [map, k] of [[fiscalLinks, id], [mpiLinks, key]]) {
  if (!map.has(k)) map.set(k, []);
  map.get(k).push(link);
 }
}
for (const raw of inventory.rows) {
 const row = raw.slice();
 for (const i of inventory.fields) row[i] = inventory.labels[row[i]];
 const [q, key, name, town, region, category, status, cost, p, v, f, m, o, start, finish, num] = row;
 const issue = issues.get(q), links = mpiLinks.get(key) || [];
 const direct = links.find(l => l.type === 'project');
 const finRow = direct && issue.source?.byId.get(direct.id);
 const fiscal = finRow && finRow.amt[2] != null ? finRow : null;
 const gap = cost == null || fiscal?.amt[2] == null ? null : Math.round((fiscal.amt[2] - cost) * 1000) / 1000;
 const r = {row, issue, key, name, town, region, category, catGroup: mpiCategoryGroup(category), status, cost, flags: [p, v, f, m, o], start, finish, num, links, fiscal, gap};
 if (!histories.has(key)) histories.set(key, {key, tokens: new Set([String(key), 'mpi' + key]), rows: []});
 const h = histories.get(key);
 if (name) h.tokens.add(norm(name));
 if (town) h.tokens.add(norm(town));
 h.rows.push(r);
}
const workbook = (i, l) => '<a href="' + esc(i.url) + '" title="' + esc(i.sheet) + ' · Excel workbook" target="_blank" rel="noreferrer">' + esc(l) + '</a>';

// Unified directory & members directly from combined.sqlite export (single source of truth)
const memberRowsByEntry = new Map();
const memberToEntry = new Map();
for (const [entry_id, source, source_id, member_name, role, first_through, last_through, latest_cost_m, record_count, note] of inventory.members) {
 const m = {entry_id, source, source_id, member_name, role, first_through, last_through, latest_cost_m, record_count, note};
 if (!memberRowsByEntry.has(entry_id)) memberRowsByEntry.set(entry_id, []);
 memberRowsByEntry.get(entry_id).push(m);
 memberToEntry.set(source === 'financial' ? source_id : 'mpi-' + source_id, entry_id);
}

const directory = [];
const entryById = new Map();
for (const row of inventory.directory) {
 const [
  entry_id, name, srcKind, entry_kind, funding,
  is_public, is_provincial, is_federal, is_municipal,
  sector, municipality, region, mpi_status,
  first_through, latest_through,
  display_cost_m, display_cost_source, display_cost_through,
  fiscal_cost_m, fiscal_through, mpi_cost_m, mpi_through,
  fiscal_series_count, mpi_series_count, fiscal_records, mpi_records, total_records,
  primary_fiscal_id, primary_mpi_id, fiscal_sector, mpi_category, note
 ] = row;
 const members = memberRowsByEntry.get(entry_id) || [];
 const fMembers = members.filter(m => m.source === 'financial');
 const mMembers = members.filter(m => m.source === 'inventory');
 const aliasSet = new Set();
 const terms = new Set([norm(entry_id), norm(name), norm(sector), norm(municipality || ''), norm(region || ''), norm(fiscal_sector || ''), norm(mpi_category || '')]);
 for (const fm of fMembers) {
  const p = projects.get(fm.source_id);
  terms.add(norm(fm.source_id));
  if (p) {
   aliasSet.add(p.name);
   terms.add(norm(p.name));
   for (const r of p.rows) { aliasSet.add(r.raw); terms.add(norm(r.raw)); }
  }
 }
 for (const mm of mMembers) {
  const h = histories.get(+mm.source_id);
  terms.add(mm.source_id); terms.add('mpi' + mm.source_id);
  if (h) {
   for (const r of h.rows) {
    if (r.name) { aliasSet.add(r.name); terms.add(norm(r.name)); }
    if (r.town) terms.add(norm(r.town));
    if (r.region) terms.add(norm(r.region));
   }
  }
 }
 aliasSet.delete(name);
 terms.delete('');
 const entry = {
  id: entry_id, name, sources: srcKind, kind: entry_kind, funding,
  is_public, is_provincial, is_federal, is_municipal,
  sector, municipality, region, mpi_status,
  first_through, latest_through,
  cost: display_cost_m, cost_source: display_cost_source, cost_through: display_cost_through,
  fiscal_cost_m, fiscal_through, mpi_cost_m, mpi_through,
  fiscal_series_count, mpi_series_count, fiscal_records, mpi_records, count: total_records,
  primary_fiscal_id, primary_mpi_id, fiscal_sector, mpi_category, note,
  hasFundingData: fMembers.length > 0 || mMembers.some(m => histories.get(+m.source_id).rows.some(r => r.flags[0] != null)),
  members, fMembers, mMembers, terms: [...terms], aliases: [...aliasSet],
  hasLatestFin: fMembers.some(fm => projects.get(fm.source_id)?.rows.at(-1)?.s.q === 'Q2026B'),
  hasLatestInv: mMembers.some(mm => histories.get(+mm.source_id)?.rows.at(-1)?.issue.q === '2025Q3'),
 };
 directory.push(entry);
 entryById.set(entry_id, entry);
}

// Populate unified directory Sector & Region filters
const uSectors = [...new Set(directory.map(e => e.sector))].sort((a, b) => a.localeCompare(b, 'en-CA'));
for (const s of uSectors) opt($('dSector'), s, s);
const uRegions = [...new Set(directory.map(e => e.region).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'en-CA'));
for (const r of uRegions) opt($('dRegion'), r, r);
opt($('dRegion'), 'Not specified (financial reports only)', '__none__');

// ---- UNIFIED DIRECTORY PANE (#projects) ----
const per = 30;
const dCols = [
 {key: 'name', label: 'Project, program or contract'},
 {key: 'sector', label: 'Location & sector'},
 {key: 'status', label: 'Inventory status'},
 {key: 'date', label: 'Last record'},
 {key: 'count', label: 'Records'},
 {key: 'cost', label: 'Estimate'},
];
let dirBack = '#projects', dirPage = 1, dirSort = '-cost', dirRows = [], activePane = '', prevBrowseSource = 'projects';

function dirFilter(e, f) {
 if (f.source === 'both' && e.sources !== 'both') return false;
 if (f.source === 'financial_any' && e.sources === 'inventory') return false;
 if (f.source === 'inventory_any' && e.sources === 'financial') return false;
 if (f.source === 'financial_only' && e.sources !== 'financial') return false;
 if (f.source === 'inventory_only' && e.sources !== 'inventory') return false;
 if (f.funding === 'public' && !e.is_public) return false;
 if (f.funding === 'provincial' && !e.is_provincial) return false;
 if (f.funding === 'ledger' && e.funding !== 'provincial_ledger') return false;
 if (f.funding === 'federal' && !e.is_federal) return false;
 if (f.funding === 'municipal' && !e.is_municipal) return false;
 if (f.funding === 'private' && (e.is_public || !e.hasFundingData)) return false;
 if (f.funding === 'unknown' && e.hasFundingData) return false;
 if (f.sector && e.sector !== f.sector) return false;
 if (f.region === '__none__' && e.region) return false;
 if (f.region && f.region !== '__none__' && e.region !== f.region) return false;
 if (f.status === 'financial_only' && e.mpi_status) return false;
 if (f.status && f.status !== 'financial_only' && e.mpi_status !== f.status) return false;
 if (f.cost) {
  if (f.cost === 'none') { if (e.cost != null) return false; }
  else {
   if (e.cost == null) return false;
   const c = e.cost;
   if (f.cost === '1' && !(c < 50)) return false;
   if (f.cost === '2' && !(c >= 50 && c < 100)) return false;
   if (f.cost === '3' && !(c >= 100 && c < 500)) return false;
   if (f.cost === '4' && !(c >= 500 && c < 1000)) return false;
   if (f.cost === '5' && !(c >= 1000)) return false;
  }
 }
 if (f.period === 'latest_fin' && !e.hasLatestFin) return false;
 if (f.period === 'latest_inv' && !e.hasLatestInv) return false;
 if (f.period === '2024_2026' && e.latest_through < '2024-01-01') return false;
 if (f.period === '2020_2023' && !(e.latest_through >= '2020-01-01' && e.latest_through <= '2023-12-31')) return false;
 if (f.period === 'earlier' && e.first_through >= '2016-01-01') return false;
 if (f.period === '2006_2015' && e.latest_through >= '2016-01-01') return false;
 if (f.period === '2016_2019' && (e.latest_through < '2016-01-01' || e.latest_through > '2019-12-31')) return false;
 if (f.terms.length && !f.terms.every(t => e.terms.some(s => s.includes(t)))) return false;
 return true;
}

function replace(hash) {
 if (location.hash !== hash) history.replaceState(null, '', hash);
}

$('filters22').onclick=()=>{
 const open=$('filterPanel').classList.toggle('expanded');
 $('filters22').setAttribute('aria-expanded',String(open));
};
function browse(n = 1) {
 const f = {
  q: $('dSearch').value,
  terms: tokensOf($('dSearch').value),
  source: $('dSource').value,
  funding: $('dFunding').value,
  sector: $('dSector').value,
  region: $('dRegion').value,
  status: $('dStatus').value,
  cost: $('dCost').value,
  period: $('dPeriod').value,
 };
 dirSort = $('dSort').value || '-cost';
 const desc = dirSort.startsWith('-'), key = dirSort.replace('-', '');
 dirRows = directory.filter(e => dirFilter(e, f));
 dirRows.sort((a, b) => {
  let cmp = 0;
  if (key === 'cost') {
   if ((a.cost == null) !== (b.cost == null)) return (a.cost == null) - (b.cost == null);
   cmp = (a.cost ?? 0) - (b.cost ?? 0);
  } else if (key === 'count') cmp = a.count - b.count;
  else if (key === 'date') cmp = a.latest_through.localeCompare(b.latest_through);
  else if (key === 'sector') cmp = a.sector.localeCompare(b.sector, 'en-CA');
  else if (key === 'status') cmp = (a.mpi_status || 'zzz').localeCompare(b.mpi_status || 'zzz', 'en-CA');
  else cmp = a.name.localeCompare(b.name, 'en-CA');
  return cmp * (desc ? -1 : 1) || a.name.localeCompare(b.name, 'en-CA');
 });

 const total = dirRows.length, pages = Math.max(1, Math.ceil(total / per));
 dirPage = Math.max(1, Math.min(pages, Math.floor(n) || 1));
 const offset = (dirPage - 1) * per;

 const params = new URLSearchParams();
 for (const [k, v] of Object.entries({
  q: f.q, source: f.source, funding: f.funding, sector: f.sector, region: f.region,
  status: f.status, cost: f.cost, period: f.period,
  sort: dirSort === '-cost' ? '' : dirSort, page: dirPage > 1 ? dirPage : ''
 })) if (v) params.set(k, v);
 dirBack = '#projects' + (params.size ? '?' + params : '');
 if (activePane === 'projects' && (location.hash || params.size)) replace(dirBack);

 $('dCount').textContent = total
  ? fmt(offset + 1) + '–' + fmt(Math.min(offset + per, total)) + ' of ' + fmt(total) + (total === 1 ? ' entry' : ' entries')
  : '0 matching entries';
 $('dPrev').disabled = dirPage === 1;
 $('dNext').disabled = dirPage >= pages;
 $('dCsv').disabled = !total;
 $('dPage').textContent = total ? 'Page ' + dirPage + ' of ' + pages : '';
 $('dEmpty').hidden = !!total;
 $('dTable').hidden = !total;
 $('dPager').hidden = total <= per;

 // Active filter chips
 const chipSpecs = [
  ['dSource', 'Source'], ['dFunding', 'Funding'], ['dSector', 'Sector'],
  ['dRegion', 'Region'], ['dStatus', 'Status'], ['dCost', 'Cost'], ['dPeriod', 'Period']
 ];
 const chips = [];
 if (f.q.trim()) chips.push(['dSearch', 'Search: "' + f.q.trim() + '"']);
 for (const [id, label] of chipSpecs) {
  const el = $(id);
  if (el.value) chips.push([id, label + ': ' + el.selectedOptions[0].textContent]);
 }
 $('dChips').innerHTML = chips.map(([id, text]) => '<button type="button" data-clear="' + id + '">' + esc(text) + ' ×</button>').join('');

 $('dHead').innerHTML = dCols.map(c => {
  const active = c.key === key;
  const attr = active ? ' aria-sort="' + (desc ? 'descending' : 'ascending') + '"' : '';
  return '<th scope="col"' + attr + '><button type="button" data-dsort="' + c.key + '">' + c.label + ' <span aria-hidden="true">' + (active ? (desc ? '↓' : '↑') : '↕') + '</span></button></th>';
 }).join('');

 $('dRows').innerHTML = dirRows.slice(offset, offset + per).map(e => {
  const pills = [];
  if (e.sources !== 'inventory') pills.push('<span class="pill fin">Financial</span>');
  if (e.sources !== 'financial') pills.push('<span class="pill inv">Inventory</span>');
  if (e.kind === 'grouped') {
   pills.push('<span class="pill grp">' + e.fiscal_series_count + ' fin · ' + e.mpi_series_count + ' MPI</span>');
  } else if (e.mpi_series_count > 1) {
   pills.push('<span class="pill grp">' + e.mpi_series_count + ' MPI IDs</span>');
  }
  const matchedAlias = f.terms.length && !f.terms.every(t => norm(e.name).includes(t))
   ? e.aliases.find(a => f.terms.every(t => norm(a).includes(t))) : '';
  const place = e.municipality
   ? esc(e.municipality) + (e.region ? '<small>' + esc(e.region) + ' · ' + esc(e.sector) + '</small>' : '<small>' + esc(e.sector) + '</small>')
   : esc(e.sector) + '<small>Province-wide / unspecified</small>';
  const srcMicro = e.cost == null ? '' : '<span class="srcTag ' + (e.cost_source === 'financial' ? 'fin' : 'inv') + '">' + (e.cost_source === 'financial' ? 'Fin.' : 'MPI') + '</span>';
  return '<tr><th scope="row">' + proj(e.id, e.name)
   + (matchedAlias ? '<span class="aliasNote">Matched: ' + esc(matchedAlias) + '</span>' : '')
   + '<div class="metaRow">' + pills.join('') + '</div></th>'
   + '<td data-label="Location & sector">' + place + '</td>'
   + '<td data-label="Status">' + statusPill(e.mpi_status) + '</td>'
   + '<td data-label="Last record">' + esc(e.latest_through) + '</td>'
   + '<td data-label="Records">' + fmt(e.count) + '</td>'
   + '<td data-label="Estimate">' + fmt(e.cost) + srcMicro + (e.cost_through && e.cost_through!==e.latest_through ? '<small>As of '+esc(e.cost_through)+'</small>' : '') + '</td></tr>';
 }).join('');
}

function dirRestore(q) {
 // Support legacy URL parameters cleanly (?source=public, ?source=fiscal, ?source=inventory)
 let src = q.get('source') || '', fund = q.get('funding') || '';
 if (src === 'public') { fund = 'public'; src = ''; }
 else if (src === 'fiscal') src = 'financial_any';
 else if (src === 'inventory') src = 'inventory_any';
 $('dSearch').value = q.get('q') || '';
 const vals = {
  dSource: src, dFunding: fund, dSector: q.get('sector') || '',
  dRegion: q.get('region') || '', dStatus: q.get('status') || '',
  dCost: q.get('cost') || '', dPeriod: q.get('period') || '',
  dSort: q.get('sort') || '-cost'
 };
 if (vals.dSort === 'recent') vals.dSort = '-date';
 for (const [id, val] of Object.entries(vals)) {
  const el = $(id); el.value = val;
  if (el.selectedIndex === -1) el.selectedIndex = 0;
 }
 browse(+q.get('page') || 1);
}

for (const id of ['dSource', 'dFunding', 'dSector', 'dRegion', 'dStatus', 'dCost', 'dPeriod', 'dSort']) {
 $(id).onchange = () => browse(1);
}
$('dSearch').oninput = () => browse(1);
$('dChips').onclick = e => {
 const id = e.target.dataset.clear;
 if (!id) return;
 $(id).value = '';
 browse(1);
};
$('dHead').onclick = e => {
 const k = e.target.closest('button')?.dataset.dsort;
 if (!k) return;
 const cur = $('dSort').value;
 const next = cur === '-' + k ? k : cur === k ? '-' + k : (k === 'name' || k === 'sector' || k === 'status' ? k : '-' + k);
 if ([...$('dSort').options].some(o => o.value === next)) $('dSort').value = next;
 else {
  // Temporary custom sort (sector/status)
  dirSort = next;
  opt($('dSort'), (next.startsWith('-') ? '↓ ' : '↑ ') + k, next);
  $('dSort').value = next;
 }
 browse(1);
};
$('dReset').onclick = $('dAgain').onclick = () => { dirRestore(new URLSearchParams()); $('dSearch').focus(); };
for (const id of ['dPrev', 'dNext']) $(id).onclick = () => {
 browse(dirPage + (id === 'dNext' ? 1 : -1));
 $('dCount').scrollIntoView({block: 'start'});
};
$('dCsv').onclick = () => csv('BC-project-directory', [
 [
  'Entry ID', 'Project', 'Sources', 'Kind', 'Funding', 'Sector', 'Municipality', 'Region',
  'Inventory status', 'First through', 'Latest through', 'Display estimate CAD millions',
  'Estimate source', 'Estimate cutoff', 'Financial estimate CAD millions', 'Financial cutoff',
  'Inventory estimate CAD millions', 'Inventory cutoff', 'Financial records', 'Inventory records',
  'Total records', 'Financial IDs', 'Inventory IDs', 'Note', 'URL'
 ],
 ...dirRows.map(e => [
  e.id, e.name, e.sources, e.kind, entryFundingSummary(e), e.sector, e.municipality, e.region,
  e.mpi_status, e.first_through, e.latest_through, e.cost, e.cost_source, e.cost_through,
  e.fiscal_cost_m, e.fiscal_through, e.mpi_cost_m, e.mpi_through,
  e.fiscal_records, e.mpi_records, e.count,
  e.fMembers.map(m => m.source_id).join(' | '),
  e.mMembers.map(m => m.source_id).join(' | '),
  e.note,
  'https://jaysonhoran.github.io/bc-capital-ledger/#' + e.id
 ])
]);

// ---- UNIFIED PROJECT DETAIL VIEW (#<entry_id> / #bc-... / #mpi-...) ----
let curEntry = null, curFinId = null, curInvId = null, curFinIdx = 0, curHistFilter = 'all', curHighlightDate = null, curPos = -1;

function drawUnifiedChart(fRows, invSeriesList, selectedFinCut) {
 const allPoints = [];
 for (const r of fRows) {
  if (r.amt[2] != null) allPoints.push({t: Date.parse(r.s.cut + 'T00:00:00Z'), cut: r.s.cut, v: r.amt[2]});
  if (r.amt[0] != null) allPoints.push({t: Date.parse(r.s.cut + 'T00:00:00Z'), cut: r.s.cut, v: r.amt[0]});
 }
 for (const s of invSeriesList) {
  for (const r of s.rows) {
   if (r.cost != null) allPoints.push({t: Date.parse(r.issue.cut + 'T00:00:00Z'), cut: r.issue.cut, v: r.cost});
  }
 }
 if (!allPoints.length) {
  $('uChart').innerHTML = '<p class="minor">No full cost estimate is available. See the reported figures below.</p>';
  return;
 }
 const W = 860, H = 250, padL = 68, padR = 24, padT = 18, padB = 34;
 const floor = H - padB;
 const tMin = Math.min(...allPoints.map(p => p.t));
 const tMax = Math.max(...allPoints.map(p => p.t));
 const maxV = Math.max(...allPoints.map(p => p.v), 1);
 const mag = Math.pow(10, Math.max(0, Math.floor(Math.log10(maxV)) - 1));
 const step = Math.max(1, Math.ceil(maxV / 4 / mag) * mag);
 const topV = step * 4;
 const xOf = t => tMin === tMax ? (padL + W - padR) / 2 : padL + (W - padL - padR) * (t - tMin) / (tMax - tMin);
 const yOf = v => floor - (v / topV) * (floor - padT);

 let svgStr = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Reported cost estimates over time" font-size="12.5">';
 // Horizontal gridlines
 for (let i = 0; i <= 4; i++) {
  const v = step * i, y = yOf(v);
  svgStr += '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y.toFixed(1) + '" stroke="#d4dfe7"/>';
  svgStr += '<text x="' + (padL - 9) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" fill="#4b6275">' + fmt(v) + '</text>';
 }
 // X-axis year ticks
 const y0 = new Date(tMin).getUTCFullYear(), y1 = new Date(tMax).getUTCFullYear();
 const inRangeYears = [];
 for (let yr = y0; yr <= y1; yr++) {
  const t = Date.UTC(yr, 0, 1);
  if (t >= tMin && t <= tMax) inRangeYears.push([yr, xOf(t)]);
 }
 if (tMin === tMax) {
  svgStr += '<text x="' + xOf(tMin).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" fill="#4b6275">' + esc(allPoints[0].cut) + '</text>';
 } else if (inRangeYears.length < 2) {
  const firstCut = allPoints.reduce((a, b) => a.t <= b.t ? a : b).cut;
  const lastCut = allPoints.reduce((a, b) => a.t >= b.t ? a : b).cut;
  svgStr += '<text x="' + padL + '" y="' + (H - 8) + '" text-anchor="start" fill="#4b6275">' + esc(firstCut) + '</text>';
  svgStr += '<text x="' + (W - padR) + '" y="' + (H - 8) + '" text-anchor="end" fill="#4b6275">' + esc(lastCut) + '</text>';
 } else {
  const stride = inRangeYears.length > 12 ? 2 : 1;
  let lastX = -Infinity;
  for (let i = 0; i < inRangeYears.length; i += stride) {
   const [yr, cx] = inRangeYears[i];
   if (cx - lastX < 44) continue;
   lastX = cx;
   svgStr += '<line x1="' + cx.toFixed(1) + '" y1="' + floor + '" x2="' + cx.toFixed(1) + '" y2="' + (floor + 5) + '" stroke="#b8c9d6"/>';
   svgStr += '<text x="' + cx.toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" fill="#4b6275">' + yr + '</text>';
  }
 }
 // Selected date guide line
 if (selectedFinCut) {
  const sx = xOf(Date.parse(selectedFinCut + 'T00:00:00Z'));
  if (sx >= padL - 2 && sx <= W - padR + 2) {
   svgStr += '<line x1="' + sx.toFixed(1) + '" y1="' + padT + '" x2="' + sx.toFixed(1) + '" y2="' + floor + '" stroke="#4b6275" stroke-dasharray="3 3" opacity=".65"/>';
  }
 }
 // Plot inventory series (teal, open circles, breaks on null)
 for (const s of invSeriesList) {
  let d = '', pts = [];
  for (const r of s.rows) {
   if (r.cost == null) { if (d) { svgStr += '<path d="' + d + '" fill="none" stroke="#0f6b64" stroke-width="2.4" stroke-linejoin="round"/>'; d = ''; } continue; }
   const cx = xOf(Date.parse(r.issue.cut + 'T00:00:00Z')), cy = yOf(r.cost);
   d += (d ? ' L' : 'M') + cx.toFixed(1) + ' ' + cy.toFixed(1);
   pts.push([cx, cy, r.issue.q + ': $' + fmt(r.cost) + 'M (MPI ' + r.key + ')']);
  }
  if (d) svgStr += '<path d="' + d + '" fill="none" stroke="#0f6b64" stroke-width="2.4" stroke-linejoin="round"/>';
  for (const [cx, cy, tip] of pts) {
   svgStr += '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="3.6" fill="#fff" stroke="#0f6b64" stroke-width="1.8"><title>' + esc(tip) + '</title></circle>';
  }
 }
 // Plot financial series (navy total + amber dashed spent)
 if (fRows.some(r => r.amt[2] != null)) {
  const fPts = fRows.filter(r => r.amt[2] != null).map(r => [xOf(Date.parse(r.s.cut + 'T00:00:00Z')), yOf(r.amt[2]), r]);
  const sPts = fRows.filter(r => r.amt[0] != null).map(r => [xOf(Date.parse(r.s.cut + 'T00:00:00Z')), yOf(r.amt[0]), r]);
  const pTotal = fPts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' ');
  svgStr += '<path d="' + pTotal + ' L' + fPts.at(-1)[0].toFixed(1) + ' ' + floor + ' H' + fPts[0][0].toFixed(1) + ' Z" fill="#164f85" opacity=".06"/>';
  svgStr += '<path d="' + pTotal + '" fill="none" stroke="#164f85" stroke-width="2.7" stroke-linejoin="round"/>';
  if (sPts.length) {
   const pSpent = sPts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' ');
   svgStr += '<path d="' + pSpent + '" fill="none" stroke="#9a5216" stroke-width="2.1" stroke-dasharray="5 3" stroke-linejoin="round"/>';
  }
  for (const [cx, cy, r] of fPts) {
   const active = r.s.cut === selectedFinCut;
   svgStr += '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="' + (active ? 5 : 3.2) + '" fill="#164f85" stroke="#fff" stroke-width="1.3"><title>' + esc(r.s.label + ': $' + fmt(r.amt[2]) + 'M (Financial)') + '</title></circle>';
  }
 }
 svgStr += '</svg>';
 $('uChart').innerHTML = svgStr;
}

function renderUnifiedFinCard() {
 const p = curFinId && projects.get(curFinId);
 if (!p) return;
 const rows = p.rows;
 curFinIdx = Math.max(0, Math.min(rows.length - 1, curFinIdx));
 const r = rows[curFinIdx];
 $('uAt').max = rows.length - 1;
 $('uAt').value = curFinIdx;
 $('uAt').disabled = rows.length === 1;
 $('uSliderWrap').hidden = rows.length <= 1;
 $('uAtLabel').textContent = r.s.label + ' · ' + (curFinIdx + 1) + ' of ' + rows.length;
 $('uFinBadge').textContent = rows.length + (rows.length === 1 ? ' report' : ' reports');
 $('uFinNum').textContent = r.share != null ? '$' + fmt(r.share) + ' million · provincial share' : r.amt[2] == null ? 'Estimate pending' : '$' + fmt(r.amt[2]) + ' million';
 $('uFinSub').textContent = r.s.label + (r.share != null ? ' · Forecast only' : ' · ' + r.s.cut) + ' · ' + p.id;
 $('uFinWhen').textContent = r.s.title;
 $('uFinSrc').innerHTML = pdf(r.s, r.page, 'PDF p. ' + r.page + ' ↗');
 $('uFinDetail').innerHTML = line('Estimated finish', esc(r.finish || '—'))
  + (r.share != null ? line('Provincial budget', fmt(r.approved)) + line('Provincial forecast', fmt(r.share), 'focus') : fields.map((f, i) => line(f, fmt(r.amt[i]), i === 2 ? 'focus' : '')).join(''));
 $('uFinCutoff').textContent = 'Published ' + r.s.date + ' · Sector: ' + r.sector + (r.raw !== p.name ? ' · Listed as: ' + r.raw : '');

 // Largest single-step revision
 const moves = rows.slice(1).map((x, k) => [x.amt[2] - rows[k].amt[2], k + 1]).filter(([d, i]) => d && rows[i].amt[2] != null && rows[i-1].amt[2] != null && rows[i].s.i === rows[i - 1].s.i + 1);
 const top = moves.sort((a, b) => Math.abs(b[0]) - Math.abs(a[0]))[0];
 $('uBig').replaceChildren();
 if (top) {
  const [d, idx] = top, a = rows[idx - 1], b = rows[idx];
  $('uBig').innerHTML = '<p><strong>Largest adjacent revision:</strong> ' + change(d) + ' million CAD (' + pdf(a.s, a.page, a.s.label) + ' → ' + pdf(b.s, b.page, b.s.label) + '). <button type="button" class="text" id="uJump">Inspect</button></p>';
  $('uJump').onclick = () => { curFinIdx = idx; renderUnifiedFinCard(); renderUnifiedChartAndHistory(); };
 }
 // Provincial explanatory notes
 const evs = ledger.events.filter(ev => ev.project === p.id).sort((a, b) => report.get(a.report).i - report.get(b.report).i);
 $('uNotes').innerHTML = evs.map(ev => '<p>' + pdf(report.get(ev.report), ev.page, report.get(ev.report).label + ' · p. ' + ev.page) + ' — ' + esc(ev.note) + '</p>').join('');

 // Update perma link
 const isLast = curFinIdx === rows.length - 1 && curFinId === curEntry.id;
 $('uPerma').href = '#' + curEntry.id + (isLast ? '' : '?at=' + r.s.q);
}

function renderUnifiedInvCard() {
 const h = curInvId && histories.get(+curInvId);
 if (!h) return;
 const rows=h.rows, sel=rows.find(r=>r.issue.cut===curHighlightDate)||rows.at(-1);
 $('issueWrap').hidden=rows.length<2;
 $('issuePick').replaceChildren();
 for(const r of rows.slice().reverse())opt($('issuePick'),iq(r.issue.q),r.issue.q);
 $('issuePick').value=sel.issue.q;
 $('uInvBadge').textContent = 'MPI ' + h.key + ' · ' + rows.length + (rows.length === 1 ? ' issue' : ' issues');
 $('uInvNum').textContent = sel.cost == null ? 'No estimate listed' : '$' + fmt(sel.cost) + ' million';
 $('uInvSub').textContent = iq(sel.issue.q) + ' (' + sel.issue.cut + ') · ' + (sel.town || '—') + (sel.region ? ', ' + sel.region : '');
 $('uInvDetail').innerHTML =
  line('Status', statusPill(sel.status))
  + line('Category', esc(sel.category || '—'))
  + line('Funding flags', esc(fundingText(sel.flags)))
  + line('Start / Finish', esc((sel.start || '—') + ' / ' + (sel.finish || '—')))
  + line('First – Latest issue', iq(rows[0].issue.q) + ' – ' + iq(rows.at(-1).issue.q))
  + line('Archived workbook', workbook(sel.issue, iq(sel.issue.q) + ' · Row ' + sel.num + ' ↗'));

 // Comparison summary when this MPI ID has direct 'project' pairs
 const paired = rows.filter(r => r.fiscal);
 if (paired.length) {
  const priced = paired.filter(r => r.gap != null);
  const eq = priced.filter(r => r.gap === 0).length;
  const lastP = sel.fiscal ? sel : paired.at(-1);
  $('uInvComp').textContent = 'Same-quarter financial comparisons: ' + priced.length + ' paired (' + eq + ' equal, ' + (priced.length - eq) + ' different). Paired quarter (' + iq(lastP.issue.q) + '): Inventory ' + fmt(lastP.cost) + ' vs Financial ' + fmt(lastP.fiscal.amt[2]) + ' ($M).';
 } else {
  const mNote = curEntry.mMembers.find(m => m.source_id === String(h.key))?.note;
  $('uInvComp').textContent = mNote || (curEntry.fMembers.length ? 'No direct same-quarter numerical comparison for this inventory ID.' : 'Tracked in the B.C. Major Projects Inventory only.');
 }
}

function renderUnifiedChartAndHistory() {
 const e = curEntry;
 const fObj = curFinId ? projects.get(curFinId) : null;
 const fRows = fObj ? fObj.rows : [];
 const selMember = curInvId ? e.mMembers.find(m => m.source_id === String(curInvId)) : null;
 const invSeries = !selMember ? [] : (
  selMember.role === 'related'
   ? [histories.get(+selMember.source_id)].filter(Boolean)
   : e.mMembers.filter(m => m.role !== 'related').map(m => histories.get(+m.source_id)).filter(Boolean)
 );
 const legendParts = [];
 if (fRows.some(r => r.share != null)) legendParts.push('<span>Provincial shares are shown separately in the table below.</span>');
 if (fRows.some(r => r.amt[2] != null)) {
  legendParts.push('<span class="legItem"><span class="legLine"></span>Financial estimate (' + esc(fObj.name) + ')</span>');
  legendParts.push('<span class="legItem"><span class="legLine spent"></span>Cost to date (Financial)</span>');
 }
 if (invSeries.length) {
  const ids = invSeries.map(s => 'MPI ' + s.key).join(' + ');
  legendParts.push('<span class="legItem"><span class="legLine inv"></span>Inventory estimate (' + ids + ')</span>');
 }
 $('uLegend').innerHTML = legendParts.join('');
 const selCut = fRows[curFinIdx]?.s.cut || curHighlightDate;
 const state=new URLSearchParams();
 if(curFinId && curFinId!==e.primary_fiscal_id)state.set('fin',curFinId);
 if(curInvId && String(curInvId)!==String(e.primary_mpi_id))state.set('mpi',curInvId);
 if(fRows.length && curFinIdx!==fRows.length-1)state.set('at',fRows[curFinIdx].s.q);
 if(curHighlightDate && curInvId)state.set('issue',$('issuePick').value);
 $('uPerma').href='#'+e.id+(state.size?'?'+state:'');
 drawUnifiedChart(fRows, invSeries, selCut);

 // Build unified chronological timeline across ALL members of this entry!
 const timeline = [];
 for (const fm of e.fMembers) {
  const p = projects.get(fm.source_id);
  if (!p) continue;
  for (const r of p.rows) {
   timeline.push({
    cut: r.s.cut, src: 'financial', srcId: p.id, pub: r.s.label, pubLink: pdf(r.s, r.page, r.s.label + ' · p. ' + r.page),
    name: r.raw, seriesLabel: e.fMembers.length > 1 ? p.name : '',
    statusFinish: r.finish ? 'Finish ' + r.finish : '—',
    cost: r.amt[2],
    details: r.share != null ? 'Provincial share · budget $' + fmt(r.approved) + 'M · forecast $' + fmt(r.share) + 'M' : 'Spent ' + fmt(r.amt[0]) + ' · Rem. ' + fmt(r.amt[1]) + ' · ' + r.sector,
    selected: curFinId === p.id && r === fRows[curFinIdx],
    rawObj: r
   });
  }
 }
 for (const mm of e.mMembers) {
  const h = histories.get(+mm.source_id);
  if (!h) continue;
  for (const r of h.rows) {
   timeline.push({
    cut: r.issue.cut, src: 'inventory', srcId: 'MPI ' + h.key, pub: iq(r.issue.q), pubLink: workbook(r.issue, iq(r.issue.q) + ' · Row ' + r.num),
    name: r.name || '—', seriesLabel: e.mMembers.length > 1 ? 'MPI ' + h.key + ' (' + mm.role.replace('_', ' ') + ')' : 'MPI ' + h.key,
    statusFinish: statusPill(r.status) + (r.finish ? '<small>Est. ' + esc(r.finish) + '</small>' : ''),
    cost: r.cost,
    details: fundingText(r.flags) + (r.start ? ' · Start ' + r.start : '') + (r.town ? ' · ' + r.town : ''),
    selected: curHighlightDate && r.issue.cut === curHighlightDate && String(h.key) === String(curInvId),
    rawObj: r
   });
  }
 }
 timeline.sort((a, b) => b.cut.localeCompare(a.cut) || (a.src === b.src ? (b.rawObj.s?.i ?? 0) - (a.rawObj.s?.i ?? 0) : a.src === 'financial' ? -1 : 1) || a.srcId.localeCompare(b.srcId));

 const filtered = curHistFilter === 'all' ? timeline : timeline.filter(x => x.src === curHistFilter);
 $('uTimelineNote').textContent = fmt(filtered.length) + ' of ' + fmt(timeline.length) + ' publication records shown (' + fmt(e.fiscal_records) + ' financial, ' + fmt(e.mpi_records) + ' inventory) · Ordered newest cutoff first.';
 $('uHistory').innerHTML = filtered.map(x =>
  '<tr' + (x.selected ? ' class="selected"' : '') + '>'
  + '<th scope="row">' + esc(x.cut) + '</th>'
  + '<td><span class="pill ' + (x.src === 'financial' ? 'fin' : 'inv') + '">' + (x.src === 'financial' ? 'Financial' : 'Inventory') + '</span></td>'
  + '<td>' + x.pubLink + '</td>'
  + '<td>' + esc(x.name) + (x.seriesLabel ? '<small>' + esc(x.seriesLabel) + '</small>' : '') + '</td>'
  + '<td>' + x.statusFinish + '</td>'
  + '<td>' + fmt(x.cost) + '</td>'
  + '<td>' + esc(x.details) + '</td></tr>'
 ).join('');
}

function openProject(entry, q = new URLSearchParams(), requestedMember = null) {
 curEntry = entry;
 curHistFilter = 'all';
 curHighlightDate = null;
 for (const b of $('uSourceTabs').querySelectorAll('button')) {
  b.setAttribute('aria-pressed', String(b.dataset.src === 'all'));
  b.hidden = (b.dataset.src === 'financial' && !entry.fMembers.length) || (b.dataset.src === 'inventory' && !entry.mMembers.length);
 }
 $('uSourceTabs').hidden = !(entry.fMembers.length && entry.mMembers.length);

 // Select requested or primary financial / inventory series
 curFinId = entry.primary_fiscal_id || entry.fMembers[0]?.source_id || null;
 curInvId = entry.primary_mpi_id ? String(entry.primary_mpi_id) : entry.mMembers[0]?.source_id || null;
 if (requestedMember) {
  if (requestedMember.startsWith('bc-') && entry.fMembers.some(m => m.source_id === requestedMember)) curFinId = requestedMember;
  if (requestedMember.startsWith('mpi-')) {
   const k = requestedMember.slice(4);
   if (entry.mMembers.some(m => m.source_id === k)) curInvId = k;
  }
 }
 if(entry.fMembers.some(m=>m.source_id===q.get('fin')))curFinId=q.get('fin');
 if(entry.mMembers.some(m=>String(m.source_id)===q.get('mpi')))curInvId=q.get('mpi');
 if (curFinId) {
  const p = projects.get(curFinId);
  const atQ = q.get('at');
  const idx = atQ ? p.rows.findIndex(r => r.s.q === atQ) : -1;
  curFinIdx = idx !== -1 ? idx : p.rows.length - 1;
 }
 if (curInvId && q.get('issue')) {
  const iss = issues.get(q.get('issue'));
  if(iss && histories.get(+curInvId).rows.some(r=>r.issue===iss)){
   curHighlightDate=iss.cut;
   if(curFinId&&!q.has('at')){
    const fRows = projects.get(curFinId).rows;
    let idx = fRows.findIndex(r => r.s.cut === iss.cut && r.s.q !== 'U2013');
    if (idx < 0) idx = fRows.findIndex(r => r.s.cut === iss.cut);
    if(idx>=0)curFinIdx=idx;
   }
  }
 }

 // Header
 $('uTitle').textContent = entry.name;
 const pills = [];
 if (entry.fMembers.length) pills.push('<span class="pill fin">Financial reports</span>');
 if (entry.mMembers.length) pills.push('<span class="pill inv">Major Projects Inventory</span>');
 if (entry.mpi_status) pills.push('<span>Last inventory status · '+statusPill(entry.mpi_status)+'</span>');
 const metaBits = [
  entry.municipality ? entry.municipality + (entry.region ? ' (' + entry.region + ')' : '') : null,
  entry.sector,
  entryFundingSummary(entry),
  entry.first_through + ' – ' + entry.latest_through,
  fmt(entry.count) + (entry.count===1?' record':' records')
 ].filter(Boolean);
 $('uSub').innerHTML = pills.join('') + '<span>' + esc(metaBits.join(' · ')) + '</span>';
 $('uPerma').href = '#' + entry.id;

 // Grouping / duplicate ID banner
 if (entry.note || entry.fMembers.length > 1 || entry.mMembers.length > 1) {
  $('uGroupNote').hidden = false;
  $('uGroupNote').textContent = entry.note || 'Multiple primary-source series are linked under this undertaking. Underlying figures from each publication are shown separately without artificial summation.';
 } else {
  $('uGroupNote').hidden = true;
 }

 // Configure two-column vs single-column source cards
 $('uFinCard').hidden = !entry.fMembers.length;
 $('uInvCard').hidden = !entry.mMembers.length;
 $('uCards').className = 'sourceGrid' + (entry.fMembers.length && entry.mMembers.length ? '' : ' one');

 // Financial series picker & member list (when >1 financial series)
 if (entry.fMembers.length > 1) {
  $('uFinPickWrap').hidden = false;
  $('uFinPick').innerHTML = '';
  for (const fm of entry.fMembers) opt($('uFinPick'), (fm.latest_cost_m == null ? '—' : '$' + fmt(fm.latest_cost_m) + 'M') + ' · ' + fm.last_through + ' — ' + fm.member_name, fm.source_id);
  $('uFinPick').value = curFinId;
  $('uFinMembers').hidden = false;
  $('uFinMembers').innerHTML = '<strong>All linked financial series (' + entry.fMembers.length + ')</strong><table><thead><tr><th>Series</th><th>Span</th><th>Latest ($M)</th></tr></thead><tbody>'
   + entry.fMembers.map(fm => '<tr class="' + (fm.source_id === curFinId ? 'currentSeries' : '') + '"><th><button type="button" class="text" data-pick-fin="' + fm.source_id + '">' + esc(fm.member_name) + '</button>' + (fm.note ? '<small style="display:block;font-weight:400;color:var(--muted)">' + esc(fm.note) + '</small>' : '') + '</th><td>' + fm.first_through.slice(0, 7) + '–' + fm.last_through.slice(0, 7) + '</td><td>' + fmt(fm.latest_cost_m) + '</td></tr>').join('')
   + '</tbody></table>';
 } else {
  $('uFinPickWrap').hidden = true;
  $('uFinMembers').hidden = true;
 }

 // Inventory ID picker & member list (when >1 MPI ID)
 if (entry.mMembers.length > 1) {
  $('uInvPickWrap').hidden = false;
  $('uInvPick').innerHTML = '';
  for (const mm of entry.mMembers) opt($('uInvPick'), 'MPI ' + mm.source_id + ' — ' + mm.member_name + ' (' + mm.role.replace('_', ' ') + ')', mm.source_id);
  $('uInvPick').value = curInvId;
  $('uInvMembers').hidden = false;
  $('uInvMembers').innerHTML = '<strong>All linked inventory IDs (' + entry.mMembers.length + ')</strong><table><thead><tr><th>MPI ID &amp; label</th><th>Span</th><th>Latest ($M)</th></tr></thead><tbody>'
   + entry.mMembers.map(mm => '<tr class="' + (mm.source_id === curInvId ? 'currentSeries' : '') + '"><th><button type="button" class="text" data-pick-inv="' + mm.source_id + '">MPI ' + mm.source_id + ' · ' + esc(mm.member_name) + '</button><small style="display:block;font-weight:400;color:var(--muted)">' + esc(mm.role.replace('_', ' ') + (mm.note ? ' — ' + mm.note : '')) + '</small></th><td>' + mm.first_through.slice(0, 7) + '–' + mm.last_through.slice(0, 7) + '</td><td>' + fmt(mm.latest_cost_m) + '</td></tr>').join('')
   + '</tbody></table>';
 } else {
  $('uInvPickWrap').hidden = true;
  $('uInvMembers').hidden = true;
 }

 // Raw expandable tables
 if (entry.fMembers.length) {
  $('uRawFin').hidden = false; $('uRawFin').open = false;
  const allFRows = entry.fMembers.flatMap(fm => (projects.get(fm.source_id)?.rows || []).map(r => ({fm, r}))).sort((a, b) => b.r.s.cut.localeCompare(a.r.s.cut) || a.fm.source_id.localeCompare(b.fm.source_id));
  $('uRawFinBody').innerHTML = allFRows.map(({fm, r}) =>
   '<tr><th scope="row">' + pdf(r.s, r.page, r.s.label) + '</th><td style="text-align:left;white-space:normal">' + esc(r.raw) + (r.share != null ? '<small>Provincial share · budget $' + fmt(r.approved) + 'M · forecast $' + fmt(r.share) + 'M</small>' : '') + (entry.fMembers.length > 1 ? '<small>' + esc(fm.source_id) + '</small>' : '') + '</td>'
   + cell(esc(r.finish || '—')) + r.amt.map(v => cell(fmt(v))).join('') + '</tr>'
  ).join('');
 } else $('uRawFin').hidden = true;

 if (entry.mMembers.length) {
  $('uRawInv').hidden = false; $('uRawInv').open = false;
  const allMRows = entry.mMembers.flatMap(mm => (histories.get(+mm.source_id)?.rows || []).map(r => ({mm, r}))).sort((a, b) => b.r.issue.cut.localeCompare(a.r.issue.cut) || a.r.key - b.r.key);
  $('uRawInvBody').innerHTML = allMRows.map(({r}) =>
   '<tr><th scope="row"><a href="#inventory?issue=' + r.issue.q + '">' + iq(r.issue.q) + '</a></th><td style="text-align:left;white-space:normal">MPI ' + r.key + ' · ' + esc(r.name || '—') + '</td>'
   + '<td style="text-align:left">' + esc(r.status || '—') + '</td>' + cell(esc(r.start || '—')) + cell(esc(r.finish || '—'))
   + '<td style="text-align:left;white-space:normal">' + esc(fundingText(r.flags)) + '</td>' + cell(fmt(r.cost)) + cell(workbook(r.issue, 'Row ' + r.num)) + '</tr>'
  ).join('');
 } else $('uRawInv').hidden = true;

 renderUnifiedFinCard();
 renderUnifiedInvCard();
 renderUnifiedChartAndHistory();

 // Back link & prev/next in current filtered directory
 $('uBack').href = prevBrowseSource === 'fiscal' ? back : prevBrowseSource === 'inventory' ? mBack : dirBack;
 $('uBack').textContent = '← ' + (prevBrowseSource === 'fiscal' ? 'Financial tables' : prevBrowseSource === 'inventory' ? 'Inventory issues' : 'Project directory');
 curPos = dirRows.findIndex(x => x.id === entry.id);
 $('uBrowse').hidden = curPos < 0;
 if (curPos >= 0) {
  $('uPos').textContent = fmt(curPos + 1) + ' of ' + fmt(dirRows.length);
  $('uPrev').disabled = curPos === 0;
  $('uNext').disabled = curPos === dirRows.length - 1;
 }
}

$('uAt').oninput = () => { curFinIdx = +$('uAt').value; renderUnifiedFinCard(); renderUnifiedChartAndHistory(); };
$('uFinPick').onchange = () => {
 curFinId = $('uFinPick').value;
 curFinIdx = projects.get(curFinId).rows.length - 1;
 for (const tr of $('uFinMembers').querySelectorAll('tbody tr')) tr.classList.toggle('currentSeries', !!tr.querySelector('[data-pick-fin="' + curFinId + '"]'));
 renderUnifiedFinCard();
 renderUnifiedChartAndHistory();
};
$('issuePick').onchange=()=>{
 curHighlightDate=issues.get($('issuePick').value).cut;
 if(curFinId){
  const fRows = projects.get(curFinId).rows;
  let i = fRows.findIndex(r => r.s.cut === curHighlightDate && r.s.q !== 'U2013');
  if (i < 0) i = fRows.findIndex(r => r.s.cut === curHighlightDate);
  if(i>=0){curFinIdx=i;renderUnifiedFinCard()}
 }
 renderUnifiedInvCard();renderUnifiedChartAndHistory();
};
$('uInvPick').onchange = () => {
 curHighlightDate=null;
 curInvId = $('uInvPick').value;
 for (const tr of $('uInvMembers').querySelectorAll('tbody tr')) tr.classList.toggle('currentSeries', !!tr.querySelector('[data-pick-inv="' + curInvId + '"]'));
 renderUnifiedInvCard();
 renderUnifiedChartAndHistory();
};
$('uFinMembers').onclick = e => {
 const id = e.target.dataset.pickFin;
 if (!id) return;
 $('uFinPick').value = id; $('uFinPick').onchange();
 for (const tr of $('uFinMembers').querySelectorAll('tbody tr')) tr.classList.toggle('currentSeries', !!tr.querySelector('[data-pick-fin="' + id + '"]'));
};
$('uInvMembers').onclick = e => {
 const id = e.target.dataset.pickInv;
 if (!id) return;
 $('uInvPick').value = id; $('uInvPick').onchange();
 for (const tr of $('uInvMembers').querySelectorAll('tbody tr')) tr.classList.toggle('currentSeries', !!tr.querySelector('[data-pick-inv="' + id + '"]'));
};
$('uSourceTabs').onclick = e => {
 const b = e.target.closest('button'); if (!b) return;
 curHistFilter = b.dataset.src;
 for (const x of $('uSourceTabs').querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
 renderUnifiedChartAndHistory();
};
$('uCopy').onclick = async () => {
 const url = 'https://jaysonhoran.github.io/bc-capital-ledger/' + $('uPerma').getAttribute('href');
 try { await navigator.clipboard.writeText(url); $('uCopy').textContent = 'Copied'; setTimeout(() => $('uCopy').textContent = 'Copy link', 1800); }
 catch { window.prompt('Copy permanent link', url); }
};
$('uExport').onclick = () => {
 if (!curEntry) return;
 const out = [['Entry ID', 'Source', 'Source ID', 'Cutoff', 'Publication', 'Published', 'Reported name', 'Status', 'Sector or category', 'Municipality', 'Region', 'Estimate CAD millions', 'Cost to date', 'Remaining', 'Internal', 'P3', 'Federal', 'Other', 'Funding flags', 'Start', 'Finish', 'Location', 'Source URL', 'Provincial budget CAD millions', 'Provincial forecast CAD millions']];
 const rows = [];
 for (const fm of curEntry.fMembers) {
  const p = projects.get(fm.source_id); if (!p) continue;
  for (const r of p.rows) rows.push([r.s.cut, [curEntry.id, 'financial', p.id, r.s.cut, r.s.q, r.s.date, r.raw, null, r.sector, null, null, r.amt[2], r.amt[0], r.amt[1], r.amt[3], r.amt[4], r.amt[5], r.amt[6], 'Provincial ledger', null, r.finish, 'p. ' + r.page, r.s.url + '#page=' + r.page, r.approved, r.share]]);
 }
 for (const mm of curEntry.mMembers) {
  const h = histories.get(+mm.source_id); if (!h) continue;
  for (const r of h.rows) rows.push([r.issue.cut, [curEntry.id, 'inventory', 'MPI ' + h.key, r.issue.cut, r.issue.q, null, r.name, r.status, r.category, r.town, r.region, r.cost, null, null, null, null, null, null, fundingText(r.flags), r.start, r.finish, 'Row ' + r.num, r.issue.url, null, null]]);
 }
 rows.sort((a, b) => b[0].localeCompare(a[0]));
 for (const [, row] of rows) out.push(row);
 csv('BC-' + curEntry.id, out);
};
for (const id of ['uPrev', 'uNext']) $(id).onclick = () => {
 const next = dirRows[curPos + (id === 'uPrev' ? -1 : 1)];
 if (next) location.hash = '#' + next.id;
};

// ---- RESEARCH, COMPARE, REPORTS, AND PUBLICATION-SNAPSHOT VIEWS ----
function svgHero(points) {
 const W = 460, H = 152, pad = 41, end = W - 16, colour = '#ffd087', ink = '#d6e8e3', step = 7500, floor = H - 26;
 const x = i => points.length === 1 ? (end + pad) / 2 : pad + (end - pad) * i / (points.length - 1);
 const y = v => floor - v / (step * 3) * (floor - 12);
 let z = '<svg viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true" focusable="false" font-size="13">';
 for (let i = 0; i <= 3; i++) {
  const v = step * i;
  z += '<path d="M' + pad + ' ' + y(v) + 'H' + end + '" stroke="' + ink + '" opacity=".23"/><text x="' + (pad - 7) + '" y="' + (y(v) + 4) + '" text-anchor="end" fill="' + ink + '">' + (v / 1000) + '</text>';
 }
 for (const i of new Set([0, ...(points.length > 7 ? [Math.floor((points.length - 1) / 2)] : []), points.length - 1])) {
  z += '<text x="' + x(i) + '" y="' + (H - 5) + '" fill="' + ink + '" text-anchor="' + (i === 0 ? 'start' : i === points.length - 1 ? 'end' : 'middle') + '">' + esc(points[i][0]) + '</text>';
 }
 const path = points.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(2) + ' ' + y(p[1]).toFixed(2)).join(' ');
 z += '<path d="' + path + ' L' + x(points.length - 1) + ' ' + floor + ' H' + x(0) + ' Z" fill="' + colour + '" opacity=".09"/>';
 z += '<path d="' + path + '" fill="none" stroke="' + colour + '" stroke-width="2.7" stroke-linejoin="round"/>';
 z += '<circle cx="' + x(points.length - 1) + '" cy="' + y(points.at(-1)[1]) + '" r="4.5" fill="' + colour + '" stroke="#113a39" stroke-width="1.4"/>';
 return z + '</svg>';
}
const cum = [0];
for (let i = 1; i < sources.length; i++) {
 let n = cum.at(-1);
 for (const [id, r] of sources[i].byId) {
  const prev = sources[i - 1].byId.get(id);
  if (prev) n += r.amt[2] - prev.amt[2];
 }
 cum.push(n);
}
['Two endpoints only', 'Eleven annual budgets', 'All reports to Budget 2026', 'All reports to September 2026', 'All reports to December 2026'].forEach((s, i) => opt($('path'), s, i));
function bridge() {
 const [, n, u, plus, minus, net, added, removed, resid, v] = ledger.comparisons[+$('path').value];
 $('bridge').innerHTML = line('Budget 2016', fmt(u)) + line('Upward revisions', change(plus)) + line('Downward revisions', change(minus)) + line('Net revisions', change(net), 'focus') + line('Entries added', change(added)) + line('Entries removed', change(removed)) + line('Unallocated', fmt(resid)) + line('Closing total', fmt(v), 'focus');
 $('pathNote').textContent = n + ' reports · Nominal CAD millions. ' + (n === 2 ? 'Only six entries matched at both endpoints. Changes to projects that entered later disappear into additions.' : 'Each pair of successive lists contributes its changes. The result includes changes in scope.');
}
$('path').onchange = bridge;
const buttons = ['budget', 'q1', 'fall'];
function opening(index) {
 buttons.forEach((id, i) => $(id).setAttribute('aria-pressed', String(index === i)));
 const end = [40, 42, 43][index], sum = cum[end];
 $('headline').textContent = bn(sum);
 $('metric').textContent = (end + 1) + ' reports · Cumulative revisions in CAD billions';
 $('trend').innerHTML = svgHero(cum.slice(0, end + 1).map((v, i) => [sources[i].q.slice(1, 5), v]));
 $('context').textContent = [
  'Budget 2026 listed $84.725 billion. The running total of revisions includes changes to projects that later left the list.',
  'The Fraser River Tunnel estimate rose by $4.344 billion between the year-end review and the first quarterly report.',
  'Net revisions rose by another $48 million, even as the total on the list fell by $2.330 billion.'
 ][index];
 $('brief-link').hidden = index !== 2;
 $('path').value = index + 2; bridge();
}
buttons.forEach((id, i) => $(id).onclick = () => opening(i));

const choices = [['Penticton patient care tower', -13], ['Abbotsford courthouse', -5], ['Royal Inland patient care tower', 0], ['Highway 1 site preparation and corridor', 2551]];
$('choices').innerHTML = choices.map(([k, v], i) => '<label><input type="checkbox" id="map' + i + '">' + k + ' (' + change(v) + ')</label>').join('');
function bounds() {
 const n = choices.reduce((v, [, x], i) => v + ($('map' + i).checked ? x : 0), 0);
 $('bounds').innerHTML = line('Separate rows', '16,948') + line('Your adjustment', change(n)) + line('Your net revisions', fmt(16948 + n), 'focus') + line('Lowest across 16 choices', '16,930') + line('Highest', '19,499');
}
$('choices').onchange = bounds;
$('savemap').onclick = () => {
 const code = Array.from('PARH', (key, i) => $('map' + i).checked ? key : '-').join('');
 const data = [['Ending report', 'Map', 'Penticton', 'Abbotsford', 'Royal Inland', 'Highway 1', 'Opening CAD millions', 'Net revisions', 'Additions', 'Removals (signed)', 'Residual', 'Closing', 'Reports']];
 for (const r of ledger.maps.filter(row => row.map === code)) {
  const s = report.get(r.end);
  data.push([s.title, code, ...Array.from(code, c => c === '-' ? 'Keep separate' : 'Combine'), sources[0].totals[2], +r.net_revisions, +r.added, +r.removed_signed, +r.residual, s.totals[2], s.i + 1]);
 }
 csv('BC-reconciliation-' + code, data);
};

// Compare pane
const start = $('start'), end = $('end'), measure = $('measure');
sources.forEach((s, i) => { if (i < sources.length - 1) opt(start, s.label, i); opt(end, s.label, i); });
fields.forEach((f, i) => opt(measure, f, i));
let comparison = [];
function pair() {
 const a = sources[+start.value], j = +measure.value;
 for (const op of end.options) op.disabled = +op.value <= a.i;
 if (+end.value <= a.i) end.value = a.i + 1;
 const b = sources[+end.value], rows = [];
 let net = 0, added = 0, left = 0;
 for (const {id, name} of alpha) {
  const l = a.byId.get(id), r = b.byId.get(id);
  if (!l && !r) continue;
  const u = l?.amt[j], v = r?.amt[j], diff = (v ?? 0) - (u ?? 0);
  if (u == null) added += diff; else if (v == null) left += diff; else net += diff;
  const state = x => !x ? 'Absent' : x.amt[j] == null ? 'Unpriced' : 'Reported';
  rows.push({id, name, u, v, diff, ls: state(l), rs: state(r), l, r});
 }
 rows.sort((x, y) => Math.abs(y.diff) - Math.abs(x.diff) || x.name.localeCompare(y.name));
 const link = r => r ? r.s.url + '#page=' + r.page : '';
 comparison = [['Entry', 'ID', 'Measure (CAD millions)', a.title, b.title, 'Earlier status', 'Later status', 'Net contribution', 'Earlier source', 'Later source'], ...rows.map(r => [r.name, r.id, fields[j], r.u, r.v, r.ls, r.rs, r.diff, link(r.l), link(r.r)])];
 $('pairs').innerHTML = rows.map(r => '<tr><th scope="row">' + proj(r.id, r.name) + '</th>' + cell(r.u == null ? r.ls : fmt(r.u)) + cell(r.v == null ? r.rs : fmt(r.v)) + cell(change(r.diff)) + '</tr>').join('');
 $('pairresult').textContent = 'Reported change ' + change(b.totals[j] - a.totals[j]) + ' million CAD. Matched amounts ' + change(net) + ', additions ' + change(added) + ', removals ' + change(left) + ', residual ' + change(b.totals[j] - a.totals[j] - net - added - left) + '. A row needs a number at both dates to count as matched. Missing amounts stay unpriced.';
}
function alignPair() {
 const a = +start.value; if (+end.value <= a) end.value = a + 1;
 pair(); replace('#compare?from=' + sources[a].q + '&to=' + sources[+end.value].q + '&by=' + measure.value);
}
start.onchange = end.onchange = measure.onchange = alignPair;
$('savepair').onclick = () => csv('BC-' + sources[+start.value].q + '-' + sources[+end.value].q + '-' + measure.value, comparison);

function watch() {
 const i = $('rule').selectedIndex, rule = ['Remaining', 'Largest', 'Last change'][i], r = ledger.picks.filter(v => v[1] === rule);
 $('rankcap').textContent = ['Estimated cost to complete', 'Total estimate', 'Absolute change from the last report'][i] + ' · CAD millions';
 $('five').innerHTML = r.map(x => '<tr><th scope="row">' + proj(x[3], x[4]) + '</th>' + cell(fmt(x[5])) + '</tr>').join('');
 const tests = ledger.tests.filter(x => x[2] === rule), sum = j => tests.reduce((v, x) => v + x[j], 0);
 $('past').textContent = 'Historical coverage ' + (100 * sum(6) / sum(5)).toFixed(2) + '% by dollars. The list caught ' + sum(8) + ' of ' + sum(7) + ' moves to a later completion year.';
}
$('rule').onchange = watch;

// Publication registers (Reports pane + Data pane)
$('register').innerHTML = allSources.slice().reverse().map(s =>
 '<tr><th scope="row">' + pdf(s, s.pages.split(/[-–]/)[0], s.title) + '</th>' + cell(s.date) + cell(s.cut) + cell(fmt(s.totals[2])) + cell('<a href="#fiscal?report=' + s.q + '">' + s.byId.size + ' →</a>') + '</tr>'
).join('');
const mpiRegHtml = [...issues.values()].reverse().map(i =>
 '<tr><th scope="row"><a href="#inventory?issue=' + i.q + '">' + iq(i.q) + '</a></th>' + cell(fmt(i.n)) + cell(fmt(i.p)) + cell(fmt(i.v)) + cell(workbook(i, i.sheet)) + '</tr>'
).join('');
$('mRegister').innerHTML = mpiRegHtml;
$('mRegisterReports').innerHTML = mpiRegHtml;

// ---- SECONDARY PUBLICATION-SNAPSHOT VIEWS (#fiscal and #inventory) ----
const find = $('find'), edition = $('edition');
const keys = ['name', 'sector', 'last', 'cost', 'diff', 'trend'];
const headings = ['Project or program', 'Sector', 'Last report', 'Estimate', 'Change', 'History'];
const pickSector = s => s.startsWith('Transportation') ? 'Transportation' : s.startsWith('Other ') ? 'Other' : s;
const sizeNames = ['', 'Under $100m', '$100m–499m', '$500m–999m', '$1bn and over'];
allSources.slice().reverse().forEach(s => opt(edition, s.label + (s.i === 43 ? ' · Latest' : ''), s.q));
const sectors = new Set();
for (const p of alpha) {
 let last = '';
 p.tokens = [...new Set([p.name, p.id, ...p.rows.map(r => r.raw)].map(norm))];
 p.rows.forEach((r, i) => {
  if (r.sector !== 'Adjusted timelines') last = pickSector(r.sector);
  r.group = last || r.sector; sectors.add(r.group); r.index = i;
 });
}
for (const [j, k] of keys.entries()) {
 if (k === 'trend') continue;
 for (const v of ['', '-']) opt($('sort'), headings[j] + (j === 2 ? (v ? ' · newest' : ' · oldest') : j < 2 ? (v ? ' Z–A' : ' A–Z') : (v ? ' ↓' : ' ↑')), v + k);
}
let facet = '', page = 1, sort = '-cost', results = [], back = '#fiscal';
function fiscalPath() {
 const p = new URLSearchParams();
 for (const [k, v] of Object.entries({q: find.value, sector: facet, report: edition.value, cost: $('size').value, change: $('revision').value, sort: sort === '-cost' ? '' : sort, page: page > 1 ? page : ''})) if (v) p.set(k, v);
 return '#fiscal' + (p.size ? '?' + p : '');
}
function spark(rows) {
 const vals = rows.map(r => r.amt[2]).filter(v => v != null);
 if (!vals.length) return '—';
 const hi = Math.max(...vals), lo = Math.min(...vals), n = vals.length;
 const x = i => n === 1 ? 43 : 2 + 82 * i / (n - 1), y = v => hi === lo ? 13 : 22 - 18 * (v - lo) / (hi - lo);
 const points = vals.map((v, i) => x(i).toFixed(1) + ',' + y(v).toFixed(1)).join(' ');
 return '<svg viewBox="0 0 88 26" aria-hidden="true" class="spark' + (lo === hi ? ' flat' : '') + '"><polyline points="' + points + '"/><circle cx="' + x(n - 1) + '" cy="' + y(vals.at(-1)) + '" r="2.5"/></svg>';
}
const hit = (h, terms) => terms.every(t => [...h.tokens].some(v => v.includes(t)));
const cross = (el, target, query, n, unit) => {
 el.href = '#' + target + (query ? '?q=' + encodeURIComponent(query) : '');
 el.textContent = fmt(n) + ' ' + unit + (n === 1 ? '' : unit.endsWith('match') ? 'es' : 's') + ' →';
};
function renderFiscal(reset = true) {
 if (reset) page = 1;
 const tokens = tokensOf(find.value), ed = report.get(edition.value);
 const counts = {'': 0}, vis = [];
 for (const p of alpha) {
  const r = ed ? ed.byId.get(p.id) : p.rows.at(-1);
  if (!r || !tokens.every(t => p.tokens.some(s => s.includes(t)))) continue;
  const cost = r.amt[2], diff = r.index && cost != null && p.rows[0].amt[2] != null ? cost - p.rows[0].amt[2] : null;
  const size = cost == null ? 0 : cost < 100 ? 1 : cost < 500 ? 2 : cost < 1000 ? 3 : 4;
  const sign = diff === null ? (r.index ? 'unknown' : 'one') : diff === 0 ? 'same' : diff > 0 ? 'up' : 'down';
  if ($('size').value && +$('size').value !== size || $('revision').value && $('revision').value !== sign) continue;
  counts['']++; counts[r.group] = (counts[r.group] || 0) + 1;
  if (!facet || r.group === facet) vis.push({p, r, name: p.name, cost, diff, sector: r.group, last: r.s.i});
 }
 const desc = sort.startsWith('-'), field = sort.replace('-', '');
 vis.sort((a, b) => {
  const u = a[field], v = b[field];
  const res = typeof u === 'string' ? u.localeCompare(v, 'en-CA') : u - v;
  return (u === null) - (v === null) || res * (desc ? -1 : 1) || a.name.localeCompare(b.name);
 });
 results = vis;
 cross($('searchAcross'), 'inventory', find.value, [...histories.values()].filter(h => hit(h, tokens)).length, tokens.length ? 'match' : 'record');
 const n = vis.length, total = Math.ceil(n / per);
 page = Math.max(1, Math.min(total || 1, page));
 const st = (page - 1) * per;
 $('sectors').innerHTML = ['', ...[...sectors].sort()].map(k => '<button data-sector="' + esc(k) + '" aria-pressed="' + (facet === k) + '">' + esc(k || 'All sectors') + '<span>' + fmt(counts[k] || 0) + '</span></button>').join('');
 $('sort').value = sort;
 $('count').textContent = n ? (st + 1) + '–' + Math.min(n, st + per) + ' of ' + n + (n === 1 ? ' entry' : ' entries') : '0 entries';
 $('active').innerHTML = [[facet, 'sector'], [sizeNames[$('size').value], 'size'], [$('revision').value ? $('revision').selectedOptions[0].textContent : '', 'revision']].filter(([v]) => v).map(([v, k]) => '<button data-remove="' + k + '">' + esc(v) + ' ×</button>').join('');
 $('filterBtn').textContent = 'Filters' + ($('active').childElementCount ? ' (' + $('active').childElementCount + ')' : '');
 $('headings').innerHTML = keys.map((k, j) => {
  const attr = k === field ? ' aria-sort="' + (desc ? 'descending' : 'ascending') + '"' : '';
  const label = (j === 2 && ed) ? 'Report' : headings[j];
  return '<th scope="col"' + attr + '>' + (j === 5 ? label : '<button data-sort="' + k + '">' + label + ' <span aria-hidden="true">' + (attr ? (desc ? '↓' : '↑') : '↕') + '</span></button>') + '</th>';
 }).join('');
 $('records').innerHTML = vis.slice(st, st + per).map(({p, r, sector, cost, diff}) => {
  const shown = r.index + 1, older = p.rows.slice(0, shown);
  const href = '#' + p.id + (ed ? '?at=' + ed.q : '');
  const alias = ed && r.raw !== p.name ? r.raw : tokens.length && !tokens.every(t => norm(p.name).includes(t)) ? p.rows.find(x => tokens.every(t => norm(x.raw).includes(t)))?.raw : '';
  return '<tr><th scope="row"><a href="' + href + '">' + esc(p.name) + '</a>' + (alias && alias !== p.name ? '<small>' + esc(alias) + '</small>' : '') + '<small class="mini">' + esc(sector) + ' · ' + r.s.label + '</small></th>' + cell(esc(sector)) + cell(r.s.label) + cell(r.share != null ? fmt(r.share) + '<small>BC share</small>' : fmt(cost)) + '<td class="' + (diff ? 'changed' : '') + '">' + change(diff) + '</td><td title="' + older.length + ' reports">' + spark(older) + '</td></tr>';
 }).join('');
 $('empty').hidden = !!n; $('list').hidden = !n; $('resultCsv').disabled = !n;
 $('pagination').hidden = total <= 1; $('prev').disabled = page === 1; $('next').disabled = page === total;
 $('pages').textContent = 'Page ' + page + ' of ' + total;
 back = fiscalPath();
 if (activePane === 'fiscal' && (location.hash || back !== '#fiscal')) replace(back);
}
$('resultCsv').onclick = () => csv('BC-fiscal-' + (edition.value || 'all'), [
 ['ID', 'Project or program', 'Source name', 'Source sector', 'First report', 'Displayed report', 'Costs through', 'Estimated finish', 'Initial estimate CAD millions', 'Estimate CAD millions', 'Change CAD millions', 'Observations to date', 'Source page', 'Record', 'Provincial budget CAD millions', 'Provincial forecast CAD millions'],
 ...results.map(({p, r, cost, diff}) => [p.id, p.name, r.raw, r.sector, p.rows[0].s.title, r.s.title, r.s.cut, r.finish, p.rows[0].amt[2], cost, diff, r.index + 1, r.s.url + '#page=' + r.page, 'https://jaysonhoran.github.io/bc-capital-ledger/#' + p.id + '?at=' + r.s.q, r.approved, r.share])
]);
function restoreFiscal(q) {
 find.value = q.get('q') || '';
 for (const [id, key] of [['edition', 'report'], ['size', 'cost'], ['revision', 'change'], ['sort', 'sort']]) {
  const el = $(id); el.value = q.get(key) || '';
  if (el.selectedIndex < 0) el.value = id === 'sort' ? '-cost' : '';
 }
 sort = $('sort').value; facet = sectors.has(q.get('sector')) ? q.get('sector') : '';
 page = Math.max(1, parseInt(q.get('page'), 10) || 1);
 renderFiscal(false);
}
$('sectors').onclick = e => { const b = e.target.closest('button'); if (!b) return; facet = b.dataset.sector; renderFiscal(); };
$('active').onclick = e => { const k = e.target.dataset.remove; if (!k) return; if (k === 'sector') facet = ''; else $(k).value = ''; renderFiscal(); };
$('clear').onclick = $('again').onclick = () => { restoreFiscal(new URLSearchParams()); find.focus(); };
$('filterBtn').onclick = () => { const open = $('refine').classList.toggle('open'); $('filterBtn').setAttribute('aria-expanded', String(open)); };
$('headings').onclick = e => { const key = e.target.closest('button')?.dataset.sort; if (!key) return; sort = key === sort ? '-' + key : sort === '-' + key ? key : keys.indexOf(key) > 1 ? '-' + key : key; renderFiscal(); };
$('sort').onchange = () => { sort = $('sort').value; renderFiscal(); };
find.oninput = edition.onchange = $('size').onchange = $('revision').onchange = () => renderFiscal();
for (const id of ['prev', 'next']) $(id).onclick = () => { page += id === 'prev' ? -1 : 1; renderFiscal(false); $('main').scrollIntoView(); };

// Inventory publication-snapshot view (#inventory)
const mFields = {q: 'mQuery', issue: 'mIssue', fund: 'mFund', region: 'mRegion', category: 'mCategory', status: 'mStatus', link: 'mLink', sort: 'mSort'};
for (const [key, id] of Object.entries(mFields)) $(id)[key === 'q' ? 'oninput' : 'onchange'] = () => mRender(1);
for (const [id, field] of [['mRegion', 'region'], ['mCategory', 'catGroup'], ['mStatus', 'status']]) {
 const values = new Set();
 for (const h of histories.values()) for (const r of h.rows) if (r[field]) values.add(r[field]);
 for (const v of [...values].sort()) opt($(id), v === 'Not classified' ? 'Not classified (pre-Q3 2011)' : v, v);
}
for (const i of [...issues.values()].reverse()) opt($('mIssue'), iq(i.q), i.q);
const funds = ['public', 'provincial', 'federal', 'municipal', 'other'];
const mCaption = 'Fiscal minus inventory, CAD millions. Estimates can differ in timing or scope, even for the same quarter.';
const mHeader = ['Issue', 'MPI ID', 'Name', 'Municipality', 'Region', 'Category', 'Status', 'Inventory CAD millions', 'Public', 'Provincial', 'Federal', 'Municipal', 'Other public', 'Start', 'Finish', 'Excel row', 'Sheet', 'Workbook', 'Linked fiscal IDs', 'Paired fiscal report', 'Fiscal CAD millions', 'Fiscal minus inventory CAD millions', 'Fiscal source'];
let mResults = [], mPage = 1, mBack = '#inventory';
function mRestore(q) {
 for (const [key, id] of Object.entries(mFields)) { const el = $(id); el.value = q.get(key) || ''; if (el.selectedIndex === -1) el.selectedIndex = 0; }
 mRender(Number(q.get('page')) || 1);
}
function mRender(pg) {
 const params = new URLSearchParams();
 for (const [k, id] of Object.entries(mFields)) if ($(id).value) params.set(k, $(id).value);
 const {q = '', issue, fund, region, category, status, link, sort: msort} = Object.fromEntries(params);
 const terms = tokensOf(q), paired = ['paired', 'different'].includes(link) || msort === 'gap';
 const rows = [];
 for (const h of histories.values()) {
  if (!hit(h, terms)) continue;
  for (let i = h.rows.length - 1; i >= 0; i--) {
   const r = h.rows[i];
   if (issue && r.issue.q !== issue || region && region !== r.region || status && status !== r.status
    || category && category !== r.catGroup) continue;
   if (fund && (fund === 'unknown' ? r.flags[0] != null : fund === 'unflagged' ? r.flags[0] !== 0 : r.flags[funds.indexOf(fund)] !== 1)) continue;
   if (link === 'linked' && !r.links.length || link === 'paired' && r.gap == null || link === 'different' && !r.gap) continue;
   rows.push(r); break;
  }
 }
 const costCmp = (a, b) => (a.cost == null) - (b.cost == null) || b.cost - a.cost;
 rows.sort((a, b) => (msort === 'recent' ? b.issue.q.localeCompare(a.issue.q) || costCmp(a, b) : msort === 'name' ? 0 : msort === 'gap' ? (a.gap == null) - (b.gap == null) || Math.abs(b.gap) - Math.abs(a.gap) : costCmp(a, b)) || (a.name || '').localeCompare(b.name || ''));
 mResults = rows;
 const n = rows.length, total = Math.max(1, Math.ceil(n / per));
 mPage = Math.max(1, Math.min(total, Math.floor(pg)));
 const offset = (mPage - 1) * per;
 if (mPage > 1) params.set('page', mPage);
 mBack = '#inventory' + (params.size ? '?' + params : '');
 if (activePane === 'inventory') replace(mBack);
 $('mExport').disabled = !n;
 $('mCount').textContent = n ? fmt(offset + 1) + '–' + fmt(Math.min(offset + per, n)) + ' of ' + fmt(n) : 'No matching records';
 cross($('mAcross'), 'fiscal', q, alpha.filter(p => hit(p, terms)).length, 'fiscal match');
 if (!terms.length) $('mAcross').textContent = 'Financial tables →';
 $('mExplain').textContent = [
  (fund === 'public' || fund === 'unflagged') ? 'Public funding flags begin in Q2 2012; earlier workbooks leave funding blank.' : '',
  funds.indexOf(fund) > 0 ? 'Funding by government level starts in Q2 2018.' : '',
  category ? 'Categories group 2011–2015 project types into the seven MPI categories; pre-Q3 2011 workbooks have no category column.' : '',
  paired ? mCaption : 'Estimates in CAD millions. A public funding flag can include projects with private funding.'
 ].filter(Boolean).join(' ');
 $('mHead').innerHTML = ['Project', 'Issue', ...(paired ? ['Inventory', 'Fiscal', 'Difference'] : ['Status', 'Funding', 'Estimate'])].map(v => '<th scope="col">' + v + '</th>').join('');
 $('mRows').innerHTML = rows.slice(offset, offset + per).map(r =>
  '<tr><th scope="row"><a href="#mpi-' + r.key + '?issue=' + r.issue.q + '">' + esc(r.name || '—') + '</a><small>' + esc(r.town || r.region) + (r.links.length ? ' · Linked to financial reports' : '') + '</small></th>'
  + cell(iq(r.issue.q)) + (paired
   ? cell(fmt(r.cost)) + cell(r.fiscal ? proj(r.fiscal.id + '?at=' + r.fiscal.s.q, fmt(r.fiscal.amt[2])) : '—') + cell(change(r.gap))
   : cell(esc(r.status)) + cell(fundingText(r.flags)) + cell(fmt(r.cost))) + '</tr>'
 ).join('');
 for (const tr of $('mRows').rows) for (const td of tr.cells) td.dataset.label = $('mHead').cells[td.cellIndex].textContent;
 $('mTable').hidden = !n;
 $('mPages').textContent = n ? mPage + ' / ' + total : '';
 $('mPrev').disabled = mPage === 1; $('mNext').disabled = mPage >= total;
}
$('mExport').onclick = () => csv('BC-inventory', [mHeader, ...mResults.map(r => [...r.row, r.issue.sheet, r.issue.url, r.links.map(l => l.id).join(' | '), r.fiscal?.s.q, r.fiscal?.amt[2], r.gap, r.fiscal ? r.fiscal.s.url + '#page=' + r.fiscal.page : null])]);
$('mReset').onclick = () => { mRestore(new URLSearchParams()); $('mQuery').focus(); };
for (const id of ['mPrev', 'mNext']) $(id).onclick = () => { mRender(mPage + (id === 'mPrev' ? -1 : 1)); $('mCount').scrollIntoView({block: 'start'}); };

// Keyboard '/' shortcut to focus active search box
document.addEventListener('keydown', e => {
 if (['projects', 'fiscal', 'inventory'].includes(activePane) && e.key === '/' && !e.ctrlKey && !e.altKey && !e.metaKey && !e.target.matches('input,select,textarea')) {
  e.preventDefault();
  const box = activePane === 'projects' ? $('dSearch') : activePane === 'inventory' ? $('mQuery') : find;
  box.focus(); box.select();
 }
});

// ---- UNIFIED ROUTER ----
const panes = [...document.querySelectorAll('[data-pane]')];
const nav = [...document.querySelectorAll('nav a')];
function route(initial = false) {
 const [rawKey, args] = location.hash.slice(1).split('?');
 const key = rawKey || '';
 const q = new URLSearchParams(args);
 const resolvedEntryId = entryById.has(key) ? key : memberToEntry.get(key) || null;
 const targets = {counting: 'data', coverage: 'data', overlap: 'analysis', scope: 'data', issues: 'data', hospital: 'analysis', review: 'analysis', annual: 'analysis', sensitivity: 'analysis', study: 'analysis', pair: 'compare'};
 const sub = Object.hasOwn(targets, key);
 const legacyFiscal = key === 'projects' && ['report', 'change'].some(k => q.has(k));

 const view = key==='project'?'projects':legacyFiscal ? 'fiscal'
  : resolvedEntryId ? 'project'
  : sub ? targets[key]
  : panes.some(x => x.dataset.pane === key) ? key : 'projects';

 const prior = activePane;
 if (prior === 'projects' || prior === 'fiscal' || prior === 'inventory') prevBrowseSource = prior;
 activePane = view;

 if (view === 'projects') dirRestore(q);
 else if (initial) dirRestore(new URLSearchParams());
 if (view === 'fiscal') restoreFiscal(q);
 if (view === 'inventory') mRestore(q);
 if (view === 'compare') {
  start.value = report.get(q.get('from'))?.i ?? 40;
  if (!start.value && q.get('from') !== 'B2016') start.value = 40;
  end.value = report.get(q.get('to'))?.i ?? 42;
  measure.value = /^[0-6]$/.test(q.get('by')) ? q.get('by') : 2;
  pair();
 }
 if (view === 'project') {
  openProject(entryById.get(resolvedEntryId), q, key !== resolvedEntryId ? key : null);
 }

 const current = panes.find(x => x.dataset.pane === view);
 panes.forEach(s => s.hidden = s !== current);
 const navHash = '#' + (view === 'project' ? 'projects' : view === 'fiscal' || view === 'inventory' ? 'reports' : view);
 nav.forEach(a => a.hash === navHash ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
 document.title = (view === 'project' && curEntry ? curEntry.name : current.querySelector('h1').textContent) + ' · B.C. Capital Ledger';

 if (sub && $(key)) {
  if ($(key).tagName === 'DETAILS') $(key).open = true;
  $(key).scrollIntoView();
 } else {
  window.scrollTo(0, 0);
  if (!initial) $('main').focus({preventScroll: true});
 }
}

document.addEventListener('click', e => {
 const a = e.target.closest('a');
 if (a?.getAttribute('href') === '#main') { e.preventDefault(); $('main').focus(); $('main').scrollIntoView(); return; }
 if (!a || e.defaultPrevented || !a.getAttribute('href')?.startsWith('#')) return;
 if (a.hash === location.hash && a.hash !== '#main') { e.preventDefault(); route(); }
});
window.addEventListener('hashchange', () => { if (location.hash !== '#main') route(); });
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
start.value = 40; end.value = 42; measure.value = 2;
opening(0); bounds(); pair(); watch(); route(true);
window.addEventListener('pageshow', e => { if (!e.persisted) { pair(); watch(); bounds(); bridge(); } });
})();
