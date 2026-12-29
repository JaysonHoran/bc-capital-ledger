"""Check provincial annual capital spending. Use --pdf-dir to re-extract the source pages."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
pages = [42, 34, 34, 36, 47, 46, 48, 49, 48, 50, 53]
fields = 'year_end report page support line budget actual prior_actual variance source'.split()


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


register = {r['report']: r for r in read(HERE.parent/'data/reports.csv')}


def extract(folder):
    import pymupdf
    rows = []
    for year, page in enumerate(pages, 2016):
        name = "Y"+str(year)
        info = register[name]
        path = folder / f"{year}.pdf"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"]
        with pymupdf.open(path) as doc:
            text = re.sub(r'[.…\s]+', ' ', doc[page-1].get_text()).replace('‐', '-')
        text = text[text.index('Taxpayer-supported Education facilities'):]
        numbers = r' ((?:[\d,]+|-) (?:[\d,]+|-) (?:[\d,]+|-))'
        sides = text.split('Self-supported commercial', 1)
        for group, block in zip(('taxpayer', 'self'), sides, strict=True):
            detail = re.findall(r'(Education facilities|Health facilities|Highways and public transit|Social [Hh]ousing|Government direct \(ministries\)|Other|Capital spending contingencies|Power generation and transmission)' + numbers, block)
            assert len(detail) >= (5 if group == 'taxpayer' else 2), (year, group)
            before = block.split('Total capital spending')[0].strip()
            total = re.search(numbers + '$', before)
            assert total, (year, before[-120:])
            for line, values in detail + [('Subtotal', total[1])]:
                a,b,c = [int(x.replace(',','').replace('-','0')) for x in values.split()]
                rows.append([year, name, page, group, line, a,b,c,b-a, info['url']+'#page='+str(page)])
        a,b,c = [int(x.replace(',','')) for x in re.search('Total capital spending'+numbers, text)[1].split()]
        rows.append([year, name, page, 'both', 'Total capital spending', a,b,c,b-a, info['url']+'#page='+str(page)])
    stream = io.StringIO(newline='')
    csv.writer(stream, lineterminator='\n').writerows([fields, *rows])
    return stream.getvalue().encode()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf-dir',type=Path)
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    source = HERE/'annual.csv'
    if args.pdf_dir:
        result = extract(args.pdf_dir)
        if args.out:
            with args.out.open('xb') as f:
                f.write(result)
        else:
            assert result == source.read_bytes()
    rows = read(source)
    assert len({(r['report'],r['support'],r['line']) for r in rows}) == len(rows)
    last = None
    for year,page in enumerate(pages, 2016):
        group = [r for r in rows if r['year_end'] == str(year)]
        report = f'Y{year}'
        for r in group:
            assert r['report']==report and int(r['page'])==page
            assert r['source']==register[report]['url']+'#page='+str(page)
            assert int(r['actual'])-int(r['budget'])==int(r['variance'])
        subs = [r for r in group if r['line']=='Subtotal']
        assert {r['support'] for r in subs} == {'taxpayer','self'}
        total, = [r for r in group if r['support']=='both']
        for field in ['budget','actual','prior_actual','variance']:
            for s in subs:
                parts = [r for r in group if r['support']==s['support'] and r['line']!='Subtotal']
                assert sum(int(r[field]) for r in parts)==int(s[field]), (report,s['support'],field)
            assert sum(int(r[field]) for r in subs)==int(total[field]), report
        actual = int(total['actual'])
        if last is not None:
            assert int(total['prior_actual'])-last == int(year==2024)
        last = actual
        print(year, total['budget'], actual, total['variance'])
    assert len(rows)==sum(1 for r in rows if 2016<=int(r['year_end'])<=2026)
    print('11 annual spending totals and 22 financing group subtotals verified.')
