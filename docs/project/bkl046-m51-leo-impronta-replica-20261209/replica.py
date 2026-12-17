"""Replay the frozen detector contrast with six disjoint RAW exposures."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


ROOT = Path(__file__).resolve().parents[1]
BASE = Path(r'O:\BKL046-CFA-Whirlpool-EOS6D-v1')
LEO = Path(r'O:\BKL046-Leo-RAW-indipendente-20261203')
NIGHTS = Path(r'O:\BKL046-EOS6D-Notti-Archivio-20261207\notti.json')
OUTPUT = Path(r'U:\coordinatore-r4-bkl046\BKL046-M51-Leo-Impronta-Replica-RAW-20261209')
PIN = '23f40b5f9f5a188368f59c95c50891a6d1019494cdc3bc3ed810cbb9abcc2140'


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def load(path, digest):
    return json.loads(exact(path, digest))


def scope_for(field, data, tail):
    reader = BASE / 'acquisisci.py'
    prefix, barrier, _ = exact(reader, PIN).decode('utf-8-sig').partition('tail = args.tail.read_bytes()')
    if not barrier:
        raise ValueError('Frozen ZIP reader boundary differs')
    scope = {'__name__': 'pinned_range_reader'}
    sys_args = sys.argv
    try:
        sys.argv = ['acquisisci.py', 'unused', 'unused']
        exec(compile(prefix, str(reader), 'exec'), scope)
    finally:
        sys.argv = sys_args
    scope.update(URL=data['originUrl'], ETAG=data['originETag'], SIZE=data['originBytes'], BUDGET=90_000_000)
    expected_tail = ('6ff2cc1be5f742a4fd020ea99413a8d7ec39928041079f7d8147c508e6a78057' if field == 'M51'
                     else '1a218ed5b2721cca90aa0d93cc9b004c773bdedf788d9ea0b116418440af1bea')
    return scope['RangeReader'], exact(tail, expected_tail)


def acquire(plan):
    field, observations, reader_class, tail = plan
    samples = []
    with TemporaryDirectory(prefix='dsg-replica-range-') as scratch:
        reader = reader_class(Path(scratch), tail)
        with ZipFile(reader) as archive:
            for i, observation in enumerate(observations, 1):
                entry = archive.getinfo(observation['member'])
                if (entry.header_offset != observation['offset'] or not 0 < entry.file_size <= 40_000_000
                        or not 0 < entry.compress_size <= 40_000_000):
                    raise ValueError('Different central directory entry')
                target = OUTPUT / f'{field}-{i}.CR2'
                raw = target.read_bytes() if target.exists() else archive.read(entry)
                if len(raw) != entry.file_size or crc32(raw) != entry.CRC or raw[8:10] != b'CR':
                    raise ValueError('Unexpected CR2 bytes')
                if not target.exists():
                    with target.open('xb') as stream:
                        stream.write(raw)
                samples.append({'member': entry.filename, 'file': target.name, 'bytes': len(raw),
                    'sha256': sha256(raw).hexdigest(), 'crc32': f'{entry.CRC:08x}',
                    'dateTimeOriginal': observation['dateTimeOriginal']})
    return field, samples, reader.ranges


def main(mode):
    previous_path = ROOT / 'BKL046-M51-Leo-Impronta-Sensore-20261209/verifica.py'
    exact(previous_path, '8cbeb5d83e856dfee323614ee29d6fcea387bb28578929cbb4eab175574ed224')
    experiment = runpy.run_path(str(previous_path))
    exact(experiment['REFERENCE'], 'dd6d50657fe0907559fe429a65b5947ff6a85c24fff517c15763a77c6989e31f')
    prior = runpy.run_path(str(experiment['REFERENCE']))
    index = load(NIGHTS, '888a7526fd63e56245c65edcc85f1a666e5049d2ef88868c4c8ed16c67f317c0')['fields']
    first = load(BASE / 'originali/acquisizione.json',
                 '95e4253dd93eca3ab2b8565bd12fe598967cd0e7fa290011bca8438db73fde36')['samples']
    adjacent = load(ROOT / 'BKL046-M51-RAW-Adiacenti-20261209/riscontro.json',
                    'f7f6163f22360619a5fd4ae67bf7c887979b40eee517607a4d24d9c8485c6807')['samples']
    leo = load(LEO / 'originali/acquisizione.json',
               '692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e')['samples']
    old = {'M51': first + adjacent, 'Leo': leo}
    old_sha = {item['sha256'] for group in old.values() for item in group}
    plans = []
    for field, home, size in [('M51', BASE, 159), ('Leo', LEO, 105)]:
        excluded = {item['member'] for item in old[field]}
        data = index[field]
        rows = sorted(data['observations'], key=lambda row: row['dateTimeOriginal'])
        if len(rows) != size or len({row['dateTimeOriginal'] for row in rows}) != size:
            raise ValueError('Different frozen EXIF index')
        available = [row for row in rows if row['member'] not in excluded]
        selected = [available[len(available)*numerator//6] for numerator in (1, 2, 5)]
        if len(available) != size - len(excluded) or any(row['model'] != 'Canon EOS 6D'
                or not row['dateTimeOriginal'].startswith('2022:03:11 ') for row in selected):
            raise ValueError('Unexpected RAW metadata')
        plans.append((field, selected, *scope_for(field, data, home / 'coda.bin')))
    receipt = OUTPUT / 'acquisizione.json'
    if mode == 'acquire':
        if receipt.exists():
            raise ValueError('Acquisition receipt already exists. Use compare.')
        OUTPUT.mkdir(exist_ok=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            captures = list(pool.map(acquire, plans))
        acquisition = {'samples': {field: rows for field, rows, _ in captures},
                       'ranges': {field: ranges for field, _, ranges in captures}, 'readerSha256': PIN}
        if len({item['sha256'] for group in acquisition['samples'].values() for item in group} - old_sha) != 6:
            raise ValueError('Acquisition overlaps prior RAW bytes')
        with receipt.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(acquisition, stream, sort_keys=True)
        print(sha256(receipt.read_bytes()).hexdigest())
        return
    if mode != 'compare' or len(sys.argv) != 3:
        raise ValueError('Required command is acquire or compare with receipt SHA-256')
    acquired = load(receipt, sys.argv[2])['samples']
    for field, selected, _, _ in plans:
        assert [row['member'] for row in acquired[field]] == [row['member'] for row in selected]
    new_sha = {item['sha256'] for group in acquired.values() for item in group}
    if len(new_sha) != 6 or old_sha & new_sha:
        raise ValueError('Replica exposures overlap')
    loader = prior['load_program']('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209',
        '1219d7be382bc92190da98d9a02b9e9aa0a43f492e4d43b14ddf339f90cb34c8')['load_images']
    noise = prior['load_program']('BKL046-M51-covarianza-fondo-RAW-20261203',
        '1297edd6c01b25a049c4c515061fb38ee766475e9a71160aabcbc920a31b7be0')['noise']
    frames = {name: loader(OUTPUT, rows, prior['VC'], prior['SHAPE']) for name,rows in acquired.items()}
    cases = {band: experiment['compare'](frames['M51'], frames['Leo'], parity,
             prior['SHAPE'], prior['sample'], noise, 433000 + 10*parity)
             for band, parity in [('red', 0), ('blue', 1)]}
    print(json.dumps({'protocol': 'BKL046_DISJOINT_FIELD_FIXED_SENSOR_REPLAY_V1',
        'acquisitionSha256': sys.argv[2], 'cases': cases, 'distinctFromPriorRawFrames': 6, 'nightCount': 1,
        'nativeExecutions': 0, 'instrumentAttribution': False, 'scientificClosure': False},
        sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
