from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).parent
sys.path[:0] = [str(root / 'runtime-overlay'), r'O:\BKL046-GaiaXP-griglia-densa-standard-v1\runtime']
def offline(event, args):
    if event == 'socket.connect':
        raise RuntimeError('Unexpected network request during replay')
sys.addaudithook(offline)

import numpy as np
import pandas as pd
from astropy.io import fits
from gaiaxpy.calibrator.calibrator import calibrate
from gaiaxpy.simulator.simulator import _simulate

targets = {
    'GD71': (3348071631670500736, 'gd71_stiswfcnic_004.fits', 'cd343c71be682cf4af45c6a7be1ef49ff5f65eeccae9ad94d7b3825df382748b'),
    'GD153': (3944400490365194368, 'gd153_stiswfcnic_004.fits', '008391418ce4ed0d3b37b7993d7fe5cbdd3dcbd422295b62e52bb19215dbf6b4'),
}
grid = np.arange(300., 1200.01, .25)
rows = []
for name, (identifier, filename, expected) in targets.items():
    path = root.parent / 'BKL046-GaiaXPy-controlli-CALSPEC-v572' / filename
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f'{name} CALSPEC hash mismatch: {actual}')
    with fits.open(path) as hdus:
        data = hdus[1].data
        wl = data['WAVELENGTH'].astype(float) / 10
        flux = data['FLUX'].astype(float) / 100
    assert min(wl) <= grid[0] and max(wl) >= grid[-1]
    rows.append({'source_id': identifier, 'flux': np.interp(grid, wl, flux)})
print('CALSPEC verified, running BP/RP forward model', flush=True)
sim, _ = _simulate(pd.DataFrame(rows), grid, release='dr4', parallel=False, save_file=False, disable_info=True)
print('BP/RP simulation complete, calibrating', flush=True)
spectra, sampled = calibrate(sim, sampling=np.arange(336., 1021., 2.), release='dr4', input_correction=True, save_file=False, disable_info=True)
for record in spectra.to_dict('records'):
    flux = np.asarray(record['flux'])
    assert flux.shape == sampled.shape and np.isfinite(flux).all()
def serial(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value))
report = {'release': 'dr4', 'observedDr4': False, 'appliedInputCorrection': True, 'sampling_nm': sampled.tolist(),
          'spectra': spectra.to_dict('records'), 'coefficients': sim.to_dict('records')}
destination = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'simulazione-corretta.json'
with destination.open('x', encoding='utf-8') as stream:
    json.dump(report, stream, default=serial, allow_nan=False)