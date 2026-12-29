"""Extract B.C.'s March 31 capital schedules from the 2016–26 Financial and Economic Reviews."""
from pathlib import Path
import csv
import hashlib
import io
import re
import subprocess
import sys

import pymupdf

ROOT = Path(__file__).resolve().parent
BASE = ('https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/'
        'government-finances/financial-economic-review/financial-economic-review-')
# First page, last page (PDF ordinals), publication month as stated on the title page.
EDITION = {
    2016: (44, 46, 8), 2017: (37, 39, 8), 2018: (38, 40, 8),
    2019: (40, 42, 7), 2020: (51, 53, 9), 2021: (49, 51, 7),
    2022: (52, 54, 9), 2023: (53, 55, 9), 2024: (53, 57, 8),
    2025: (54, 59, 8), 2026: (57, 62, 9)
}
SECTORS = {
    'School districts': 'Schools',
    'Schools': 'Schools',
    'Post-secondary institutions': 'Post-secondary',
    'Health facilities': 'Health',
    'Transportation': 'Transportation',
    'Housing': 'Housing',
    'Other taxpayer-supported': 'Other taxpayer-supported',
    'Approved projects with adjusted timelines': 'Adjusted timelines',
    'Power generation and transmission': 'Power',
    'Other self-supported': 'Other self-supported',
}
SOURCE_FIELDS = 'report,title,published,through,url,sha256,pages,notes'.split(',')
ROW_FIELDS = 'report,page,sector,kind,name,finish,spent,remaining,total,internal,p3,federal,other'.split(',')
GRAND = {'Total $50 million projects', 'Total projects over $50 million'}
AGGREGATES = GRAND | {'Total taxpayer-supported', 'Total self-supported'}


def lines(page):
    """Use the header to locate columns, and text baselines to assemble lines."""
    spans = [s for block in page.get_text('dict')['blocks'] for line in block.get('lines', [])
             for s in line['spans'] if s['text'].strip()]
    h = next(s for s in spans if s['text'].strip() == 'Completion')
    headers = sorted((s for s in spans if s['bbox'][0] >= h['bbox'][0]
                      and abs(s['origin'][1] - h['origin'][1]) < 1.5), key=lambda s: s['bbox'][0])
    assert len(headers) == 8, page.number + 1
    bounds = [h['bbox'][0] - 2] + [(p['bbox'][2] + q['bbox'][0])/2
                                     for p, q in zip(headers, headers[1:])]
    grouped = []
    for s in sorted(spans, key=lambda s: s['origin'][1]):
        # Skip headers and superscript references. Baseline offsets reach 3 pt.
        y = s['origin'][1]
        if y < h['origin'][1] + 4 or y > 734 or s['size'] <= 5.6:
            continue
        if not grouped or y - grouped[-1][0]['origin'][1] > 3.9:
            grouped.append([])
        grouped[-1].append(s)
    for row in grouped:
        cols = ['']*9
        for s in sorted(row, key=lambda s: s['bbox'][0]):
            x = (s['bbox'][0] + s['bbox'][2]) / 2
            cols[sum(x >= b for b in bounds)] += ' ' + s['text'].strip()
        yield [' '.join(re.sub(r'[.…]{2,}.*$', '', cell).split()) for cell in cols]


def project_rows(doc, year):
    start, end, _ = EDITION[year]
    sector = ''
    prefix = ''
    pending = []
    self_supported = False
    for number in range(start, end + 1):
        for name, finish, *money in lines(doc[number-1]):
            if money[0] in ('Taxpayer-supported', 'Self-supported'):
                self_supported = money[0] == 'Self-supported'
                continue
            if not name and not finish and set(money) <= {'', '-'}:
                continue
            if 'continued' in name.lower():
                continue
            # In 2023 Housing and Other are subgroups of one printed subtotal.
            if year == 2023 and name in {'Housing', 'Other'}:
                continue
            if name in SECTORS:
                assert not pending, (year, number, pending)
                sector = SECTORS[name]
                if self_supported and name == 'Transportation':
                    sector = 'Transportation (self-supported)'
                prefix = ''
                continue
            if name in {'BC Hydro', 'Columbia River power projects'}:
                prefix = name
                continue
            if not finish and not name.startswith('Total'):
                assert set(money) <= {'', '-'}, (year, number, name, money)
                pending.append(name)
                continue
            if name.startswith('Total'):
                assert not pending, (year, number, pending)
                aggregate = name in AGGREGATES
                category = 'Total' if aggregate else sector
                kind = 'aggregate' if aggregate else 'subtotal'
            else:
                category, kind = sector, 'project'
                finish = finish.removeprefix('0 ')  # 2019 PDF contains stray zero glyphs.
                assert re.fullmatch(r'20\d\d|TBC|TBD', finish), (year, number, name, finish)
                if pending and sector != 'Power' and name.startswith(('– ', '- ')):
                    # A parent heading may apply to several dash-indented subprojects.
                    parent = []
                    while pending and not pending[0].startswith(('– ', '- ')):
                        parent.append(pending.pop(0))
                    if parent:
                        prefix = ' '.join(parent).rstrip(' –-')
                elif (pending and sector != 'Power' and not pending[0].startswith(('– ', '- '))
                      and any(t.startswith(('– ', '- ')) for t in pending)):
                    i = next(i for i, t in enumerate(pending) if t.startswith(('– ', '- ')))
                    prefix = ' '.join(pending[:i]).rstrip(' –-')
                    pending = pending[i:]
                name = re.sub(r'\s+[.…]+$', '', ' '.join(pending + [name]))
                name = name.replace('Mica SF gas', 'Mica SF6 gas')  # Preserve the printed subscript.
                pending.clear()
                if name.startswith(('– ', '- ')):
                    assert prefix, (year, number, name)
                    name = prefix + ' – ' + name[2:]
                else:
                    assert sector != 'Power', (year, number, name)
            clean = [None if t == 'TBD' else 0 if t in ('', '-') else int(t.replace(',', ''))
                     for t in money]
            assert clean[0] + clean[1] == clean[2] == sum(n or 0 for n in clean[3:]), (year, number, name, clean)
            assert category and name
            yield (f'Y{year}', number, category, kind, name, finish, *clean)
            if name in GRAND:
                assert number == end
                return
    raise ValueError(f'No grand total for {year}')


def verify(rows):
    projects = [r for r in rows if r[3] == 'project']
    assert len({(r[2],r[4]) for r in projects}) == len(projects)
    self_supported = {'Power','Other self-supported','Transportation (self-supported)'}
    for row in rows:
        sector, kind, name = row[2:5]
        if kind == 'project':
            continue
        if kind == 'subtotal':
            group = [r for r in projects if r[2] == sector]
        elif name in GRAND:
            group = projects
        elif name == 'Total self-supported':
            group = [r for r in projects if r[2] in self_supported]
        elif name == 'Total taxpayer-supported':
            group = [r for r in projects if r[2] not in self_supported]
        else:
            raise ValueError(name)
        sums = tuple(sum(r[i] or 0 for r in group) for i in range(6,13))
        residual = tuple(a - b for a, b in zip(sums, row[6:]))
        expected = (0,)*7
        if row[0] == 'Y2017' and (name == 'Total taxpayer-supported' or name in GRAND):
            expected = (0, 1, 1, 1, 0, 0, 0)
        assert group and residual == expected, (row, sums)
    return len(projects)


def encoded(rows):
    out = io.StringIO(newline='')
    csv.writer(out).writerows(rows)
    return out.getvalue().encode('utf-8')


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    entries, registry = [ROW_FIELDS], [SOURCE_FIELDS]
    for year, (first, last, month) in EDITION.items():
        path = ROOT/f'{year}.pdf'
        url = BASE + path.name
        if '--fetch' in sys.argv and not path.exists():
            raw = subprocess.check_output(['curl', '--max-time', '90', '--retry', '2', '-fsSL',url])
            assert raw.startswith(b'%PDF')
            path.write_bytes(raw)
        with pymupdf.open(path) as doc:
            rows = list(project_rows(doc,year))
        count = verify(rows)
        print(f'Y{year}  {count} observations  {rows[-1][8]:,} million CAD')
        entries.extend(rows)
        table = '2.10' if year < 2019 else '2.12' if year == 2019 else '2.7'
        note = f'Table {table}. March 31 costs. Published month from title page.'
        if year == 2017:
            note += ' Taxpayer-supported and overall project row sums exceed printed remaining cost, total and internal/borrowing by $1 million each.'
        if year in (2021, 2022, 2023, 2026):
            note += ' Undetermined contributions are blank.'
        registry.append([f'Y{year}',f'{year} British Columbia Financial and Economic Review',
                         f'{year}-{month:02}',f'{year}-03-31',url,hashlib.sha256(path.read_bytes()).hexdigest(),
                         f'{first}-{last}',note])
    for name, rows in [('sources.csv',registry), ('rows.csv',entries)]:
        result = encoded(rows)
        if '--write' in sys.argv:
            (ROOT/name).write_bytes(result)
        else:
            assert (ROOT/name).read_bytes() == result, name


if __name__ == '__main__':
    main()
