"""Acquire three preselected consecutive lights from the pinned M51 source ZIP."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


BASE = Path(r'O:\BKL046-CFA-Whirlpool-EOS6D-v1')
NIGHTS = Path(r'O:\BKL046-EOS6D-Notti-Archivio-20261207')
OUT = Path(r'U:\coordinatore-r4-bkl046\BKL046-M51-RAW-Adiacenti-20261209-originali')
READER_PIN = '23f40b5f9f5a188368f59c95c50891a6d1019494cdc3bc3ed810cbb9abcc2140'


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def main():
    night = json.loads(exact(NIGHTS / 'notti.json',
        '888a7526fd63e56245c65edcc85f1a666e5049d2ef88868c4c8ed16c67f317c0'))['fields']['M51']
    old = json.loads((BASE / 'originali/acquisizione.json').read_bytes())['samples']
    index = sorted(night['observations'], key=lambda row: row['dateTimeOriginal'])
    if len(index) != 159 or len({row['dateTimeOriginal'] for row in index}) != 159:
        raise ValueError('Frozen order differs')
    pivot = next(i for i, row in enumerate(index) if row['member'] == old[1]['member'])
    selection = index[pivot+1:pivot+4]
    if len(selection) != 3 or set(row['member'] for row in selection) & {row['member'] for row in old}:
        raise ValueError('Cohorts overlap')
    if any(row['model'] != 'Canon EOS 6D' or not row['dateTimeOriginal'].startswith('2022:03:11 ')
           for row in selection):
        raise ValueError('Selected cohort metadata differs')
    source = exact(BASE / 'acquisisci.py', READER_PIN)
    definition, barrier, _ = source.decode('utf-8-sig').partition('tail = args.tail.read_bytes()')
    if not barrier:
        raise ValueError('Range reader entry boundary differs')
    saved = sys.argv
    scope = {'__name__': 'pinned_range_reader'}
    try:
        sys.argv = ['acquisisci.py', 'unused', 'unused']
        exec(compile(definition, str(BASE / 'acquisisci.py'), 'exec'), scope)
    finally:
        sys.argv = saved
    tail = exact(BASE / 'coda.bin', scope['TAIL_PIN'])
    if (scope['URL'], scope['ETAG'], scope['SIZE']) != (night['originUrl'], night['originETag'], night['originBytes']):
        raise ValueError('Remote source revision differs')
    OUT.mkdir(exist_ok=True)
    observed = []
    with TemporaryDirectory(prefix='m51-adjacent-ranges-') as name:
        reader = scope['RangeReader'](Path(name), tail)
        with ZipFile(reader) as archive:
            for number, row in enumerate(selection, 1):
                entry = archive.getinfo(row['member'])
                if entry.header_offset != row['offset'] or not 0 < entry.file_size <= 40_000_000:
                    raise ValueError('Central-directory entry differs')
                target = OUT / f'sample-{number}.CR2'
                data = target.read_bytes() if target.exists() else archive.read(entry)
                if len(data) != entry.file_size or crc32(data) != entry.CRC or data[8:10] != b'CR':
                    raise ValueError('CR2 size, CRC or identifier differs')
                if not target.exists():
                    with target.open('xb') as stream:
                        stream.write(data)
                observed.append({**row, 'file': target.name, 'bytes': len(data),
                                 'sha256': sha256(data).hexdigest(), 'crc32': f'{entry.CRC:08x}'})
                print(f'Verified {target.name}', file=sys.stderr, flush=True)
    if {row['sha256'] for row in observed} & {row['sha256'] for row in old}:
        raise ValueError('Same RAW bytes in both cohorts')
    print(json.dumps({'protocol': 'BKL046_M51_ADJACENT_SAME_NIGHT_RAW_V1',
        'samples': observed, 'readerSha256': READER_PIN, 'selection': 'first three EXIF-ordered lights after historical middle exposure',
        'archiveETag': night['originETag'], 'archiveUrl': night['originUrl'],
        'sameNight': True, 'newRawFrames': len(observed), 'nativeExecutions': 0,
        'scientificClosure': False}, sort_keys=True))


if __name__ == '__main__':
    main()
