from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

root = Path(__file__).parent
overlay = root.parent / 'BKL046-Gaia-DR4-Standard-ACS-20261209' / 'runtime-overlay'
sys.path[:0] = [str(overlay), r'O:\BKL046-GaiaXP-griglia-densa-standard-v1\runtime']
import pyarrow.parquet as pq

base = 'https://gaia-dr4.eu-1.cdn77-storage.com/'
prefix = 'Gaia/gdr4/Spectroscopy/XpContinuousMeanSpectrum/'
targets = {'110': (740620316527646848, 740629662375842048, 740667801685447936)}
ns = {'s': 'http://s3.amazonaws.com/doc/2006-03-01/'}

def listing(region):
    params = urllib.parse.urlencode({'prefix': prefix + f'data/region={region}/'})
    with urllib.request.urlopen(base + '?' + params, timeout=30) as reply:
        result = ET.fromstring(reply.read())
    assert result.findtext('s:IsTruncated', namespaces=ns) == 'false'
    return [(e.findtext('s:Key', namespaces=ns), int(e.findtext('s:Size', namespaces=ns)),
             e.findtext('s:ETag', namespaces=ns)) for e in result.findall('s:Contents', ns)]

def byte_range(key, size, etag, offset):
    request = urllib.request.Request(base + key, headers={'Range': f'bytes={offset}-{size - 1}', 'If-Match': etag})
    with urllib.request.urlopen(request, timeout=30) as reply:
        if reply.status != 206 or reply.headers['Content-Range'] != f'bytes {offset}-{size - 1}/{size}':
            raise ValueError(f'Unexpected HTTP range for {key}')
        return reply.read()

def find(candidate):
    region, (key, size, etag) = candidate
    raw = byte_range(key, size, etag, max(0, size - 65536))
    assert raw[-4:] == b'PAR1'
    length = struct.unpack('<I', raw[-8:-4])[0] + 8
    if length > len(raw):
        raw = byte_range(key, size, etag, size - length)
    footer = pq.read_metadata(io.BytesIO(b'PAR1' + raw[-length:]))
    indices = [i for i in range(len(footer.schema)) if footer.schema.column(i).path == 'source_id']
    assert len(indices) == 1
    relevant = []
    for group in range(footer.num_row_groups):
        stats = footer.row_group(group).column(indices[0]).statistics
        if not stats or not stats.has_min_max:
            raise ValueError(f'Missing source bounds in {key}, group {group}')
        if any(stats.min <= source <= stats.max for source in targets[region]):
            relevant.append(group)
    return (region, key, size, etag, relevant)

candidates = [(region, entry) for region in targets for entry in listing(region)]
print(f'Inspecting {len(candidates)} Parquet footers', flush=True)
with ThreadPoolExecutor(max_workers=8) as pool:
    checked = list(pool.map(find, candidates))
observed = []
manifest = []
for region, key, size, etag, groups in checked:
    if not groups:
        continue
    path = root / Path(key).name
    request = urllib.request.Request(base + key, headers={'If-Match': etag})
    print(f'Downloading {path.name} with {len(groups)} candidate row group(s)', flush=True)
    checksum = sha256()
    with urllib.request.urlopen(request, timeout=60) as reply, path.open('xb') as out:
        while chunk := reply.read(1024 * 1024):
            checksum.update(chunk)
            out.write(chunk)
    assert path.stat().st_size == size
    parquet = pq.ParquetFile(path)
    table = parquet.read_row_groups(groups)
    import pyarrow as pa
    import pyarrow.compute as pc
    matches = table.filter(pc.is_in(table['source_id'], value_set=pa.array(targets[region],type=pa.int64())))
    observed.extend(matches.to_pylist())
    manifest.append(dict(candidateSourceIds=targets[region],url=base+key,bytes=size,etag=etag,
                         sha256=checksum.hexdigest(),groups=groups,matches=len(matches)))
assert sorted(row['source_id'] for row in observed) == sorted(source for group in targets.values() for source in group), manifest
with (root / 'coefficienti.json').open('x',encoding='utf-8') as out:
    json.dump({'release':'dr4','observed':True,'objectsChecked':len(checked),'objectsRead':manifest,
               'rows':observed},out,sort_keys=True,allow_nan=False,default=str)