"""Re-extract published facts from the archived provincial workbooks (openpyxl 3.1)."""
import csv
import hashlib
import io
from pathlib import Path
import sys
from urllib.request import urlopen

import openpyxl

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

def clean(value):
    return ' '.join(str(value).split()) if value is not None else ''

def extract(issue, data):
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    full, *regions = [s for s in book if s.title != 'Sheet13'][-9:]
    rows = iter(full.values)
    names = [aliases.get(v,v) for v in next(rows)]
    facts = []
    for number, cells in enumerate(rows,2):
        x = dict(zip(names,cells))
        if not x['PROJECT_ID']:
            assert not any(cells), (issue, number)
            continue
        def flag(field):
            v = x.get(field)
            if v is None:
                return ''
            assert type(v) is bool, (issue, number, field, v)
            return int(v)
        facts.append([issue, int(x['PROJECT_ID']), clean(x['PROJECT_NAME']),
                      clean(x['MUNICIPALITY']), clean(x['REGION']).split('. ',1)[-1],
                      clean(x['PROJECT_CATEGORY_NAME']), clean(x['PROJECT_STATUS']),
                      clean(x['ESTIMATED_COST']), flag('PUBLIC_FUNDING_IND'),
                      flag('PROVINCIAL_FUNDING'), flag('FEDERAL_FUNDING'),
                      flag('MUNICIPAL_FUNDING'), flag('OTHER_PUBLIC_FUNDING'),
                      clean(x['STANDARDIZED_START_DATE']), clean(x['STANDARDIZED_COMPLETION_DATE']), number])
    ids = [r[1] for r in facts]
    assert len(set(ids)) == len(ids)
    regional = []
    for sheet in regions:
        rows = iter(sheet.values)
        i = next(rows).index('PROJECT_ID')
        regional.extend(int(r[i]) for r in rows if r[i])
    # Regional tabs contain an additional row in each of these issues.
    extra = {'2017Q2':[3784], '2017Q3':[3822]}.get(issue,[])
    assert sorted(regional) == sorted(ids + extra), (issue, len(regional), len(ids),set(ids)^set(regional))
    book.close()
    return full.title, facts

def encode(rows):
    stream = io.StringIO()
    csv.writer(stream,lineterminator='\n').writerows(rows)
    return stream.getvalue().encode('utf8')

if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O')
    out = [columns]
    for r in csv.DictReader((base/'issues.csv').open(encoding='utf8')):
        issue = r['issue']
        if len(sys.argv)>1:
            data = (Path(sys.argv[1])/(issue.lower()+'.xlsx')).read_bytes()
        else:
            with urlopen(r['workbook'], timeout=90) as response:
                data = response.read()
        assert hashlib.sha256(data).hexdigest() == r['sha256'], issue
        sheet, facts = extract(issue,data)
        assert sheet == r['worksheet'] and len(facts) == int(r['records'])
        out.extend(facts)
    assert encode(out) == (base/'observations.csv').read_bytes()
    print('Verified workbook hashes, regional IDs and all inventory facts.')
