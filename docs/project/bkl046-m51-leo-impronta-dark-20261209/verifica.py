"""Use matched-length dark exposures to test the fixed-coordinate contrast."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parents[1]
DARK = Path(r'O:\BKL046-M51-EOS6D-dark-limite-v1\dark')
REPLICA = Path(r'U:\coordinatore-r4-bkl046\BKL046-M51-Leo-Impronta-Replica-RAW-20261209')


def exact(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Unexpected file {path.name}')
    return raw


def main():
    experiment_path = ROOT / 'BKL046-M51-Leo-Impronta-Sensore-20261209/verifica.py'
    exact(experiment_path, '8cbeb5d83e856dfee323614ee29d6fcea387bb28578929cbb4eab175574ed224')
    experiment = runpy.run_path(str(experiment_path))
    exact(experiment['REFERENCE'], 'dd6d50657fe0907559fe429a65b5947ff6a85c24fff517c15763a77c6989e31f')
    prior = runpy.run_path(str(experiment['REFERENCE']))
    noise, cohorts = prior['prepare']()
    loader = prior['load_program']('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209',
        '1219d7be382bc92190da98d9a02b9e9aa0a43f492e4d43b14ddf339f90cb34c8')['load_images']
    first_leo = prior['parsed'](experiment['LEO'] / 'acquisizione.json',
        '692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e')['samples']
    holdout = prior['parsed'](REPLICA / 'acquisizione.json',
        'd2fe85608c90a73cc011b0decc06ad504bf14943f4bab10f90da45e152adce4c')['samples']
    dark = prior['parsed'](DARK / 'acquisizione.json',
        '3ed8e3e796346a9062729df49b81dd5d635fb65633a29b8ec6e2fddb8137e5de')['samples']
    read = lambda folder, rows: loader(folder, rows, prior['VC'], prior['SHAPE'])
    frames = {name: images for name, images, _, _, _ in cohorts}
    frames['leoOriginal'] = read(experiment['LEO'], first_leo)
    frames['m51Holdout'] = read(REPLICA, holdout['M51'])
    frames['leoHoldout'] = read(REPLICA, holdout['Leo'])
    inputs = {name: [row['sha256'] for row in samples] for name, _, _, samples, _ in cohorts}
    inputs.update(leoOriginal=[row['sha256'] for row in first_leo], m51Holdout=[row['sha256'] for row in holdout['M51']],
        leoHoldout=[row['sha256'] for row in holdout['Leo']], dark=[row['sha256'] for row in dark])
    if any(len(group) != 3 for group in inputs.values()) or len({pin for group in inputs.values() for pin in group}) != 18:
        raise ValueError('Different light and dark RAW inventory')
    darks = read(DARK, dark)
    datasets = [(name, images, darks) for name, images in frames.items()]
    datasets.append(('darkSelfControl', darks[1:2], [darks[0], darks[2]]))
    cases = {}
    for i, (name, left, right) in enumerate(datasets):
        cases[name] = {band: experiment['compare'](left, right, parity, prior['SHAPE'],
            prior['sample'], noise, 434000 + 100*i + 10*parity)
            for band, parity in [('red', 0), ('blue', 1)]}
    print(json.dumps({'protocol': 'BKL046_FIXED_SENSOR_DARK_CONTROL_V1', 'cases': cases,
        'inputSha256': inputs, 'sameDarkTripletReused': True, 'darkMatchingTemperatureVerified': False,
        'instrumentAttribution': False, 'nativeExecutions': 0, 'scientificClosure': False},
        sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
