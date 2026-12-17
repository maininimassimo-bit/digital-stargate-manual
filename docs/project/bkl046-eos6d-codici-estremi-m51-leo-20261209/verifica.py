"""Verify fixed detector high codes on separate M51 and Leo RAW exposures."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
H = Path(r'U:\coordinatore-r4-bkl046')
O = Path('O:/')
VC = Path(r'C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\node')
REPLICA = H / 'BKL046-M51-Leo-Impronta-Replica-RAW-20261209'
PHASES = ('R', 'G1', 'G2', 'B')
WHITE = 12507
PLATEAU = (14042, 14043)


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f'Input differs: {path.name}')
    return raw


def catalog():
    observed = json.loads(exact(ROOT / 'BKL046-M51-Leo-Impronta-Dark-20261209/riscontro.json',
        '36ee415e4d2a5221277251d6c408dbcf7c3701ff7576de664714592aa48725f2'))['inputSha256']
    folders = {'sparse': O / 'BKL046-CFA-Whirlpool-EOS6D-v1/originali',
        'adjacent': H / 'BKL046-M51-RAW-Adiacenti-20261209-originali',
        'leoOriginal': O / 'BKL046-Leo-RAW-indipendente-20261203/originali',
        'dark': O / 'BKL046-M51-EOS6D-dark-limite-v1/dark',
        'm51Holdout': REPLICA, 'leoHoldout': REPLICA}
    if set(observed) != set(folders) or len({pin for group in observed.values() for pin in group}) != 18:
        raise ValueError('Previous input inventory differs')
    return {group: [(folders[group] / f'{prefix.get(group,"sample")}-{i}.CR2', pin)
                   for i,pin in enumerate(pins, 1)]
            for group,pins in observed.items()
            for prefix in [{'m51Holdout':'M51','leoHoldout':'Leo'}]}


def measure(camera):
    image = camera.raw_image_visible
    phase = camera.raw_colors_visible[:2,:2]
    if (image.shape != (3670,5496) or
            (camera.sizes.top_margin,camera.sizes.left_margin) != (38,72) or
            not np.array_equal(phase, [[0,1],[3,2]]) or camera.camera_white_level_per_channel != [WHITE]*4):
        raise ValueError('RAW geometry, Bayer phase or white code differs')
    output = {}
    for label, (dy,dx) in zip(PHASES, [(0,0),(0,1),(1,0),(1,1)], strict=True):
        plane = image[dy::2,dx::2]
        y,x = np.nonzero(plane >= WHITE)
        above = {(int(yy)*2+dy,int(xx)*2+dx):int(plane[yy,xx]) for yy,xx in zip(y,x,strict=True)}
        output[label] = above
    return output


def main():
    wheel = exact(ROOT / 'BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl',
        'fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562')
    exact(VC / 'msvcp140.dll','59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685')
    measured = {}
    with TemporaryDirectory(prefix='dsg-raw-codes-',ignore_cleanup_errors=True) as scratch:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(scratch)
        sys.path.insert(0,scratch)
        with os.add_dll_directory(str(Path(scratch) / 'rawpy')), os.add_dll_directory(str(VC)):
            import rawpy
            if rawpy.libraw_version != (0,21,4):
                raise ValueError('RAW decoder changed')
            for group, items in catalog().items():
                measured[group] = []
                for path, pin in items:
                    with rawpy.imread(BytesIO(exact(path,pin))) as camera:
                        measured[group].append((pin,measure(camera)))
        sys.path.remove(scratch)
    darks = measured.pop('dark')
    lights = [row for group in measured.values() for row in group]
    phases = {}
    for label in PHASES:
        dark_set = [set(row[label]) for _,row in darks]
        always_dark = set.intersection(*dark_set)
        any_dark = set.union(*dark_set)
        always_light = set.intersection(*(set(row[label]) for _,row in lights))
        groups = {}
        for name, rows in measured.items():
            groups[name] = []
            for pin, row in rows:
                sites = row[label]
                beyond_dark = sites.keys() - any_dark
                groups[name].append({'rawSha256':pin, 'atOrAboveDecoderWhite':len(sites),
                    'onAllDarkSites':len(sites.keys() & always_dark), 'notSeenInAnyDark':len(beyond_dark),
                    'notSeenInAnyDarkAtPlateau':sum(sites[xy] in PLATEAU for xy in beyond_dark)})
        phases[label] = {'allDarkSites':len(always_dark), 'anyDarkSites':len(any_dark),
            'allLightSites':len(always_light), 'allLightAndAllDarkSites':len(always_light & always_dark),
            'allLightOutsideAnyDark':len(always_light - any_dark), 'groups':groups}
    print(json.dumps({'protocol':'BKL046_EOS6D_EXTREME_RAW_CFA_TWO_FIELDS_V1', 'phases':phases,
        'whiteDecoderDN':WHITE, 'plateauDN':PLATEAU, 'lightFrames':len(lights), 'darkFrames':len(darks),
        'temperatureVerified':False, 'physicalSaturationInferred':False, 'nativeExecutions':0,
        'scientificClosure':False},sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
