"""Check ordered XISF digests alongside the frozen F06 numerical oracle."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'BKL051-F06-M51-Oracolo-Intero-20261209'
ORACLE = HERE.parent / 'BKL051-F06-PREPARE-Durata-Intera-20261209' / 'replica-offline/package/tools/scientific_transients/calibration_pair_integer_oracle.py'


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(file, expected):
    raw = file.read_bytes()
    if sha(raw) != expected:
        raise ValueError(f'Archived file differs: {file.name}')
    return raw


def measurements(pair, oracle):
    rows = []
    for row in pair['regions']:
        axes = [row['left'], row['right'], row['difference']]
        shape = dict(row['region'])
        name = shape.pop('regionRef')
        rows.append({'regionRef': name, 'geometry': shape, 'samples': row['samples'],
                     'moments': [oracle['moments'](row['samples'], axis['sumAdu'], axis['sumSquaresAdu2']) for axis in axes],
                     'minima': [axis['minAdu'] / 65535 for axis in axes],
                     'maxima': [axis['maxAdu'] / 65535 for axis in axes],
                     'nativeZeroSamples': row['zeroSamples'], 'nativeOneSamples': row['maxSamples']})
    return {'protocol': 'DSG_CALIBRATION_PAIR_SPATIAL_INTEGER_ORACLE_V1',
            'axes': ['LEFT', 'RIGHT', 'LEFT_MINUS_RIGHT'], 'regions': rows}


def ordered(left, right):
    difference = np.subtract(left, right, dtype=np.int32).astype('<i4', copy=False)
    return {'left': sha(left.astype('<u2', copy=False).tobytes()),
            'right': sha(right.astype('<u2', copy=False).tobytes()), 'leftMinusRight': sha(difference.tobytes())}


def permute(image):
    result = image.copy()
    result[0:2, :256] = image[[1, 0], :256]
    return result


def main(root, node):
    reference_file = BASE / 'riscontro.json'
    reference = json.loads(pinned(reference_file, 'bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d'))
    baseline = BASE / 'verifica.py'
    pinned(baseline, '822fbeca447c362a2ddb456aaddf03eca39108711d8ff7ba3fc2ec6d626d3873')
    decode = runpy.run_path(str(baseline))['decode']
    pinned(ORACLE, '968bcf7f2acf49d105bad4ab90bdfba9472f63aa3584a93db1977b033bd6953d')
    oracle = runpy.run_path(str(ORACLE))
    computed = json.loads(subprocess.run([str(node), str(HERE / 'esegui.cjs'), str(root), str(reference_file)],
                                         capture_output=True, check=True, timeout=90).stdout)
    custody, envelope = (json.loads(pinned(root / 'material' / name, reference['sourcePins'][name]))
                         for name in ('custody.json', 'calibration-envelope.json'))
    files = {row['inputRef']: row for row in custody['copies']}
    headers = {row['inputRef']: row['envelope'] for row in envelope['rows']}
    reports = []
    for pair, actual in zip(reference['pairs'], computed['observations'], strict=True):
        assert pair['pairRef'] == actual['pairRef']
        images = []
        for ref in pair['inputRefs']:
            row = files[ref]
            file = Path(row['path'])
            assert file.parent == root / 'inputs'
            images.append(decode(pinned(file, row['sha256']), headers[ref]))
        left, right = images
        expected = measurements(pair, oracle)
        nominal = ordered(left, right)
        permuted = ordered(permute(left), permute(right))
        assert all(nominal[key] != permuted[key] for key in nominal)
        assert actual['nominal']['orderedSha256'] == nominal and actual['permuted']['orderedSha256'] == permuted
        for name in ('nominal', 'permuted'):
            result = oracle['compare'](expected, actual[name]['statistics'])
            assert result['state'] == 'PASS' and result['valuesCompared'] == 160
        reports.append({'pairRef': pair['pairRef'], 'inputRefs': pair['inputRefs'], 'orderedSha256': nominal,
                        'permutedOrderedSha256': permuted, 'regionalValuesAcceptedPerVariant': 160})
    assert len(reports) == 5
    return {'schema': 'DSG_F06_ORDERED_PIXELS_OFFLINE_V1', 'geometry': [2752, 2160],
            'encoding': computed['encoding'], 'matchedIndependentImplementations': True,
            'permutedPairsAcceptedByRegionalComparator': len(reports), 'orderedAxesChangedByPermutation': 3 * len(reports),
            'pairs': reports, 'scientificAcceptance': False, 'nativeTrial': False, 'admissionRequested': False}


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
