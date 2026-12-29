"""Re-extract published facts from the archived provincial workbooks (Python 3.11+ stdlib only)."""
import csv
import hashlib
import io
from pathlib import Path
import re
import struct
import sys
from urllib.request import urlopen
import xml.etree.ElementTree as ET
import zipfile

base = Path(__file__).resolve().parent
columns = ('issue mpi_id name municipality region category status cost_m public provincial '
           'federal municipal other_public start finish source_row').split()
aliases = {'ProjID':'PROJECT_ID', 'ProjNm':'PROJECT_NAME', 'EstCost':'ESTIMATED_COST',
           'MuniNm':'MUNICIPALITY', 'Region':'REGION', 'ProjCat':'PROJECT_CATEGORY_NAME',
           'Status':'PROJECT_STATUS', 'Public':'PUBLIC_FUNDING_IND',
           'Province':'PROVINCIAL_FUNDING', 'PROVINVIAL_FUNDING':'PROVINCIAL_FUNDING',
           'Federal':'FEDERAL_FUNDING', 'Municipal':'MUNICIPAL_FUNDING',
           'Other Province':'OTHER_PUBLIC_FUNDING', 'Start Q':'STANDARDIZED_START_DATE',
           'Compl Q':'STANDARDIZED_COMPLETION_DATE'}
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def clean(value):
    return ' '.join(str(value).replace('_x000D_', ' ').split()) if value is not None else ''


def norm_region(value):
    r = re.sub(r'^\d+\.\s*', '', clean(value))
    return 'Thompson-Okanagan' if r == 'Thompson/Okanagan' else r


def _col_idx(ref):
    idx = 0
    for ch in re.match(r'^([A-Z]+)', ref).group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _read_xlsx_sheets(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ss = []
        if 'xl/sharedStrings.xml' in z.namelist():
            root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in root.findall('m:si', NS):
                ss.append(''.join(t.text or '' for t in si.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t')))
        wb = ET.fromstring(z.read('xl/workbook.xml'))
        meta = [(s.attrib['name'], s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'])
                for s in wb.findall('.//m:sheet', NS)]
        rels = {r.attrib['Id']: r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        sheets = []
        for sname, rid in meta:
            tgt = rels[rid].lstrip('/')
            if not tgt.startswith('xl/'):
                tgt = 'xl/' + tgt
            rows = []
            for row in ET.fromstring(z.read(tgt)).findall('.//m:sheetData/m:row', NS):
                rnum = int(row.attrib['r'])
                vals = {}
                for c in row.findall('m:c', NS):
                    ci = _col_idx(c.attrib['r'])
                    t = c.attrib.get('t')
                    v = c.find('m:v', NS)
                    if t == 's' and v is not None:
                        vals[ci] = ss[int(v.text)]
                    elif t == 'b' and v is not None:
                        vals[ci] = (v.text == '1')
                    elif t == 'inlineStr':
                        vals[ci] = ''.join(x.text or '' for x in c.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t'))
                    elif v is not None:
                        vals[ci] = v.text
                rows.append((rnum, vals))
            sheets.append((sname, rows))
        return sheets


def _ole2_stream(data, target='Workbook'):
    sec_shift = struct.unpack_from('<H', data, 30)[0]
    sec_size = 1 << sec_shift
    num_fat = struct.unpack_from('<I', data, 44)[0]
    dir_start = struct.unpack_from('<I', data, 48)[0]
    difat_start = struct.unpack_from('<I', data, 68)[0]
    num_difat = struct.unpack_from('<I', data, 72)[0]
    def read_sec(sid):
        return data[(sid + 1) * sec_size:(sid + 2) * sec_size]
    fat_secs = list(struct.unpack_from('<109I', data, 76))
    cur = difat_start
    for _ in range(num_difat):
        if cur >= 0xFFFFFFFA:
            break
        ents = struct.unpack_from(f'<{sec_size // 4}I', read_sec(cur), 0)
        fat_secs.extend(ents[:-1])
        cur = ents[-1]
    fat = []
    for s in [s for s in fat_secs[:num_fat] if s < 0xFFFFFFFA]:
        fat.extend(struct.unpack_from(f'<{sec_size // 4}I', read_sec(s), 0))
    def read_chain(start, size=None):
        out, s, seen = bytearray(), start, set()
        while s < 0xFFFFFFFA and s not in seen:
            seen.add(s)
            out.extend(read_sec(s))
            s = fat[s]
        return bytes(out[:size]) if size is not None else bytes(out)
    dir_bytes = read_chain(dir_start)
    for off in range(0, len(dir_bytes), 128):
        ent = dir_bytes[off:off + 128]
        if len(ent) < 128:
            break
        nlen = struct.unpack_from('<H', ent, 64)[0]
        if nlen < 2:
            continue
        if ent[:nlen - 2].decode('utf-16le', errors='replace').lower() == target.lower():
            return read_chain(struct.unpack_from('<I', ent, 116)[0], struct.unpack_from('<I', ent, 120)[0])
    raise KeyError(target)


def _read_xls_first(data):
    wb = _ole2_stream(data, 'Workbook')
    pos, recs = 0, []
    while pos + 4 <= len(wb):
        rt, rl = struct.unpack_from('<HH', wb, pos)
        recs.append((pos, rt, wb[pos + 4:pos + 4 + rl]))
        pos += 4 + rl
    def parse_sst(idx):
        _, _, first = recs[idx]
        _, unique = struct.unpack_from('<II', first, 0)
        chunks = [first[8:]]
        j = idx + 1
        while j < len(recs) and recs[j][1] == 0x003C:
            chunks.append(recs[j][2])
            j += 1
        ci, off = 0, 0
        def ensure(n):
            nonlocal ci, off
            if off + n <= len(chunks[ci]):
                r = chunks[ci][off:off + n]
                off += n
                return r
            out = bytearray()
            while len(out) < n:
                if off >= len(chunks[ci]):
                    ci += 1
                    off = 0
                t = min(n - len(out), len(chunks[ci]) - off)
                out.extend(chunks[ci][off:off + t])
                off += t
            return bytes(out)
        def read_chars(nc, u16):
            nonlocal ci, off
            out, rem = [], nc
            while rem > 0:
                if off >= len(chunks[ci]):
                    ci += 1
                    u16 = bool(chunks[ci][0] & 1)
                    off = 1
                bpc = 2 if u16 else 1
                t = min(rem, (len(chunks[ci]) - off) // bpc)
                out.append(chunks[ci][off:off + t * bpc].decode('utf-16le' if u16 else 'latin1'))
                off += t * bpc
                rem -= t
            return ''.join(out)
        res = []
        for _ in range(unique):
            if off >= len(chunks[ci]):
                ci += 1
                off = 0
            cch = struct.unpack_from('<H', ensure(2), 0)[0]
            fl = ensure(1)[0]
            rt_runs = struct.unpack_from('<H', ensure(2), 0)[0] if (fl & 8) else 0
            ext_sz = struct.unpack_from('<I', ensure(4), 0)[0] if (fl & 4) else 0
            res.append(read_chars(cch, bool(fl & 1)))
            if rt_runs:
                ensure(rt_runs * 4)
            if ext_sz:
                ensure(ext_sz)
        return res
    def decode_rk(rk):
        v = (struct.unpack('<i', struct.pack('<I', rk & 0xFFFFFFFC))[0] >> 2) if (rk & 2) else struct.unpack('<d', b'\x00\x00\x00\x00' + struct.pack('<I', rk & 0xFFFFFFFC))[0]
        if rk & 1:
            v /= 100.0
        return int(v) if isinstance(v, float) and v.is_integer() else v
    sst, sheets_meta = [], []
    for i, (rp, rt, p) in enumerate(recs):
        if rt == 0x00FC:
            sst = parse_sst(i)
        elif rt == 0x0085:
            so = struct.unpack_from('<I', p, 0)[0]
            cch, fl = p[6], p[7]
            sheets_meta.append((p[8:8 + cch * 2].decode('utf-16le') if (fl & 1) else p[8:8 + cch].decode('latin1'), so))
        elif rt == 0x000A:
            break
    pos_idx = {r[0]: i for i, r in enumerate(recs)}
    sn, so = sheets_meta[0]
    rows = {}
    j = pos_idx[so] + 1
    while j < len(recs):
        _, rt, p = recs[j]
        if rt == 0x000A:
            break
        elif rt == 0x00FD:
            r, c, _, si = struct.unpack_from('<HHHI', p, 0)
            rows.setdefault(r + 1, {})[c] = sst[si]
        elif rt == 0x0204:
            r, c, _, cch = struct.unpack_from('<HHHH', p, 0)
            fl = p[8]
            rows.setdefault(r + 1, {})[c] = p[9:9 + cch * 2].decode('utf-16le') if (fl & 1) else p[9:9 + cch].decode('latin1')
        elif rt == 0x0203:
            r, c, _, num = struct.unpack_from('<HHHd', p, 0)
            rows.setdefault(r + 1, {})[c] = int(num) if num.is_integer() else num
        elif rt == 0x027E:
            r, c, _, rk = struct.unpack_from('<HHHI', p, 0)
            rows.setdefault(r + 1, {})[c] = decode_rk(rk)
        elif rt == 0x00BD:
            r, fc = struct.unpack_from('<HH', p, 0)
            lc = struct.unpack_from('<H', p, len(p) - 2)[0]
            for k in range(lc - fc + 1):
                rows.setdefault(r + 1, {})[fc + k] = decode_rk(struct.unpack_from('<I', p, 4 + k * 6 + 2)[0])
        elif rt == 0x0205:
            r, c, _, bv, ie = struct.unpack_from('<HHHBB', p, 0)
            if not ie:
                rows.setdefault(r + 1, {})[c] = bool(bv)
        elif rt == 0x0006:
            r, c = struct.unpack_from('<HH', p, 0)
            rb = p[6:14]
            if rb[6:] == b'\xff\xff':
                if rb[0] == 0 and j + 1 < len(recs) and recs[j + 1][1] == 0x0207:
                    sp = recs[j + 1][2]
                    scch = struct.unpack_from('<H', sp, 0)[0]
                    sf = sp[2]
                    rows.setdefault(r + 1, {})[c] = sp[3:3 + scch * 2].decode('utf-16le') if (sf & 1) else sp[3:3 + scch].decode('latin1')
                elif rb[0] == 1:
                    rows.setdefault(r + 1, {})[c] = bool(rb[2])
            else:
                num = struct.unpack('<d', rb)[0]
                rows.setdefault(r + 1, {})[c] = int(num) if num.is_integer() else num
        j += 1
    return sn, sorted(rows.items())


def _extract_early(issue, data):
    sn, rows = _read_xls_first(data) if data[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' else _read_xlsx_sheets(data)[0]
    rmap = dict(rows)
    is_searchable = (4 in rmap and any(clean(v).rstrip(':').lower() in ('projid', 'project id') for v in rmap[4].values()))
    facts = []
    if is_searchable:
        hdr = {ci: clean(v).rstrip(':').lower() for ci, v in rmap[4].items() if v is not None}
        def fc(*cands):
            for c in cands:
                for ci, h in hdr.items():
                    if h == c:
                        return ci
            return None
        c_id = fc('projid', 'project id')
        c_nm = fc('projnm', 'project name')
        c_ty = fc('projtyp', 'project type', 'projecttype')
        c_rg = fc('region')
        c_mu = fc('muninm', 'municipality')
        c_co = fc('estcost', 'estimated cost', 'est cost (mil)', 'est cost ($mil)', 'est cost ($million)', 'est cost ($million', 'estcost ($million)')
        c_st = fc('status')
        c_pu = fc('public')
        c_sd = fc('standardized start date', 'start date', 'start')
        c_cd = fc('standardized completion date', 'completion date', 'complete', 'compl', 'finish date', 'finish')
        assert all(x is not None for x in [c_id, c_nm, c_ty, c_rg, c_mu, c_co, c_st]), (issue, hdr)
        prefixed = clean(rmap[5].get(c_id)).upper().startswith('ID:')
        for rnum, vals in rows:
            if rnum <= 4:
                continue
            idv = clean(vals.get(c_id))
            if not idv:
                assert not any(clean(x) for x in vals.values()), (issue, rnum)
                continue
            idv = re.sub(r'^ID:\s*', '', idv, flags=re.I)
            assert idv.isdigit(), (issue, rnum, idv)
            mid = int(idv)
            name = clean(vals.get(c_nm))
            if prefixed and name.endswith(','):
                name = name[:-1].strip()
            cat = clean(vals.get(c_ty))
            if cat == 'Mining Mining':
                cat = 'Mining'
            elif cat == 'Residentila':
                cat = 'Residential'
            st = re.sub(r'^Status:\s*', '', clean(vals.get(c_st)), flags=re.I)
            cv = re.sub(r'^Est\.\s*Cost\s*\(\$\s*million\):\s*', '', clean(vals.get(c_co)), flags=re.I)
            if cv in ('', '?', 'N/A', 'n/a', '-', 'tbd', 'TBD'):
                cost = ''
            else:
                f = float(cv.replace(',', ''))
                cost = str(int(f)) if f.is_integer() else str(f)
            if c_pu is not None:
                pv = vals.get(c_pu)
                if pv is None or pv == '':
                    pub = ''
                elif isinstance(pv, bool):
                    pub = int(pv)
                elif str(pv).strip().upper() in ('TRUE', '1'):
                    pub = 1
                elif str(pv).strip().upper() in ('FALSE', '0'):
                    pub = 0
                else:
                    raise AssertionError((issue, rnum, pv))
            else:
                pub = ''
            sd = re.sub(r'^Start:\s*', '', clean(vals.get(c_sd)), flags=re.I) if c_sd is not None else ''
            cd = re.sub(r'^(?:Finish|Compl):\s*', '', clean(vals.get(c_cd)), flags=re.I) if c_cd is not None else ''
            if sd == '?': sd = ''
            if cd == '?': cd = ''
            facts.append([issue, mid, name, clean(vals.get(c_mu)), norm_region(vals.get(c_rg)),
                          cat, st, cost, pub, '', '', '', '', sd, cd, rnum])
    else:
        start_row = 2 if not re.match(r'^\d+\.\s+', clean(rmap[1].get(0))) else 1
        for rnum, vals in rows:
            if rnum < start_row or not any(clean(x) for x in vals.values()):
                continue
            rs = {ci: clean(v) for ci, v in vals.items() if v is not None}
            id_col = next(ci for ci, s in rs.items() if re.match(r'^ID:\s*\d+$', s, re.I))
            mid = int(re.sub(r'^ID:\s*', '', rs[id_col], flags=re.I))
            name = rs.get(2, '')
            if name.endswith(','):
                name = name[:-1].strip()
            st = sd = cd = cost = ''
            for ci in range(6, 12):
                s = rs.get(ci, '')
                if s.startswith('Status:'): st = s[7:].strip()
                elif s.startswith('Start:'): sd = s[6:].strip()
                elif s.startswith('Finish:'): cd = s[7:].strip()
                elif s.startswith('Est. Cost'):
                    cv = re.sub(r'^Est\.\s*Cost\s*\(\$\s*million\):\s*', '', s, flags=re.I).strip()
                    if cv not in ('', '?', 'N/A', 'n/a', '-'):
                        f = float(cv.replace(',', ''))
                        cost = str(int(f)) if f.is_integer() else str(f)
            if sd == '?': sd = ''
            if cd == '?': cd = ''
            facts.append([issue, mid, name, rs.get(1, ''), norm_region(rs.get(0, '')),
                          '', st, cost, '', '', '', '', '', sd, cd, rnum])
    ids = [r[1] for r in facts]
    assert len(set(ids)) == len(ids), (issue, 'duplicate IDs')
    return sn, facts


def completion(value):
    # The 2025Q3 workbook includes a date-formatted Excel serial among quarter strings.
    text = clean(value)
    if re.fullmatch(r'[0-9]{5}', text):
        from datetime import date, timedelta
        return (date(1899, 12, 30) + timedelta(days=int(text))).isoformat()
    return text


def _extract_modern(issue, data):
    sheets = [s for s in _read_xlsx_sheets(data) if s[0] != 'Sheet13'][-9:]
    (full_name, full_rows), *regions = sheets
    rmap = dict(full_rows)
    maxc = max(rmap[1]) + 1
    names = [aliases.get(rmap[1].get(i), rmap[1].get(i)) for i in range(maxc)]
    facts = []
    for number, vals in full_rows:
        if number == 1:
            continue
        x = {names[i]: vals.get(i) for i in range(len(names))}
        if not x.get('PROJECT_ID'):
            assert not any(v not in (None, '') for v in vals.values()), (issue, number)
            continue
        def flag(field):
            v = x.get(field)
            if v is None or v == '':
                return ''
            assert isinstance(v, bool), (issue, number, field, v)
            return int(v)
        cost_v = x.get('ESTIMATED_COST')
        cost = ''
        if cost_v is not None and str(cost_v).strip() != '':
            f = float(str(cost_v).strip())
            cost = str(int(f)) if f.is_integer() else str(f)
        facts.append([issue, int(float(x['PROJECT_ID'])), clean(x['PROJECT_NAME']),
                      clean(x['MUNICIPALITY']), clean(x['REGION']).split('. ', 1)[-1],
                      clean(x['PROJECT_CATEGORY_NAME']), clean(x['PROJECT_STATUS']),
                      cost, flag('PUBLIC_FUNDING_IND'), flag('PROVINCIAL_FUNDING'),
                      flag('FEDERAL_FUNDING'), flag('MUNICIPAL_FUNDING'),
                      flag('OTHER_PUBLIC_FUNDING'), clean(x['STANDARDIZED_START_DATE']),
                      completion(x['STANDARDIZED_COMPLETION_DATE']), number])
    ids = [r[1] for r in facts]
    assert len(set(ids)) == len(ids)
    regional = []
    for _, rrows in regions:
        rhdr = dict(rrows)[1]
        i = next(ci for ci, v in rhdr.items() if v == 'PROJECT_ID')
        regional.extend(int(float(vals[i])) for rnum, vals in rrows if rnum > 1 and vals.get(i))
    extra = {'2017Q2': [3784], '2017Q3': [3822]}.get(issue, [])
    assert sorted(regional) == sorted(ids + extra), (issue, len(regional), len(ids), set(ids) ^ set(regional))
    return full_name, facts


def extract(issue, data):
    return _extract_early(issue, data) if issue < '2016Q1' else _extract_modern(issue, data)


def encode(rows):
    stream = io.StringIO()
    csv.writer(stream, lineterminator='\n').writerows(rows)
    return stream.getvalue().encode('utf8')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O')
    out = [columns]
    only_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    subset_mode = '--subset' in sys.argv
    checked = 0
    for r in csv.DictReader((base / 'issues.csv').open(encoding='utf8')):
        issue = r['issue']
        ext = '.xls' if r['workbook'].lower().endswith('.xls') else '.xlsx'
        if only_dir is not None:
            cand = only_dir / (issue.lower() + ext)
            if not cand.exists():
                if subset_mode:
                    continue
                raise FileNotFoundError(cand)
            data = cand.read_bytes()
        else:
            with urlopen(r['workbook'], timeout=90) as response:
                data = response.read()
        assert hashlib.sha256(data).hexdigest() == r['sha256'], issue
        sheet, facts = extract(issue, data)
        assert sheet == r['worksheet'] and len(facts) == int(r['records']), (issue, sheet, len(facts))
        out.extend(facts)
        checked += 1
    if subset_mode:
        assert checked, "No workbooks found"
        checked_issues = {r[0] for r in out[1:]}
        expected = [columns] + [row for row in list(csv.reader((base / 'observations.csv').open(encoding='utf8')))[1:] if row[0] in checked_issues]
        assert encode(out) == encode(expected), 'subset mismatch'
        print(f'Verified {checked} local workbooks ({len(out) - 1} rows) byte for byte against observations.csv.')
    else:
        assert encode(out) == (base / 'observations.csv').read_bytes()
        print(f'Verified all {checked} workbook hashes and {len(out) - 1} inventory facts.')
