"""Report recurrent task multisets across sampling runs without changing any input or result."""
from pathlib import Path
from collections import defaultdict
import csv
root = Path(__file__).resolve().parents[1]
def stream(m, source):
    stem = ('survey/inputs' if source == 'main' else 'survey/small' if source == 'small' else 'inputs') + str(m)
    with (root/'data'/(stem+'.txt')).open() as inp, (root/'results'/(stem.replace('inputs','runs')+'.csv')).open() as run:
        for line, row in zip(inp, csv.DictReader(run), strict=True):
            i, proc, band, n, *pairs = map(int, line.split())
            assert (i,proc,band,n)==tuple(int(row[k]) for k in ('id','m','bin','n'))
            assert proc==m and len(pairs)==2*n
            key = bytes(v for pair in sorted(zip(pairs[::2],pairs[1::2])) for v in pair)
            yield key, bytes(pairs), (int(row['lts_fail'])>0 or int(row['cap_fail'])>0)
def check(m, other):
    # The second source has at most 25,000 retained entries per m.
    candidates = defaultdict(set)
    affected = set()
    for key,order,fail in stream(m,other):
        candidates[key].add(order)
        if fail:
            affected.add(key)
    shared, ordered = set(), set()
    for key,order,fail in stream(m,'main'):
        if key in candidates:
            shared.add(key)
            if order in candidates[key]:
                ordered.add(order)
            if fail:
                affected.add(key)
    print(f'm={m}, main vs {other}: {len(shared)} shared multisets, {len(ordered)} identical ordered lists, '
          f'{len(affected & shared)} shared multisets with an LTS or LTS+cap failure in either source.')
if __name__ == '__main__':
    for m in (2,4,8):
        check(m,'fixed')
        if m!=8:
            check(m,'small')

