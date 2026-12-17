from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).parent
overlay = root.parent / 'BKL046-Gaia-DR4-Standard-ACS-20261209' / 'runtime-overlay'
sys.path[:0] = [str(overlay), r'O:\BKL046-GaiaXP-griglia-densa-standard-v1\runtime']
def offline(event, args):
    if event == 'socket.connect':
        raise RuntimeError('Unexpected network request')
sys.addaudithook(offline)

import numpy as np
import pandas as pd
from gaiaxpy.calibrator.calibrator import calibrate

raw = (root.parent / 'BKL046-Gaia-DR4-Coorte-ACS-Extension-20261209' / 'coefficienti.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'd00f282bef19183d3ce65d63b64edbf7196509acd96d780a3f7848144a3e87f3'
input_data = json.loads(raw)
assert input_data['observed'] and input_data['release'] == 'dr4'
ids = (740620316527646848, 740629662375842048, 740667801685447936)
assert tuple(row['source_id'] for row in input_data['rows']) == ids
for row in input_data['rows']:
    assert row['solution_id'] == 4545785689505005568
    for band in ('bp','rp'):
        n = row[f'{band}_n_parameters']
        for field,size in [('coefficients', n), ('coefficient_errors', n),
                           ('coefficient_correlations', n * (n - 1) // 2)]:
            k = f'{band}_{field}'
            row[k] = np.asarray(row[k], dtype=float)
            assert row[k].shape == (size,) and np.all(np.isfinite(row[k]))
spectra, grid = calibrate(pd.DataFrame(input_data['rows']), sampling=np.arange(336.,1021.,2.),
                          release='dr4', input_correction=True, save_file=False, disable_info=True, with_correlation=True)
output = []
for row in spectra.to_dict('records'):
    flux, error = row['flux'], row['flux_error']
    assert flux.shape == grid.shape == error.shape
    assert np.all(np.isfinite(flux)) and np.all(np.isfinite(error))
    output.append(dict(source_id=int(row['source_id']),flux=flux.tolist(),flux_error=error.tolist(),correlation=row['correlation'].tolist()))
report = dict(observedDr4=True,release='dr4',inputSha256=hashlib.sha256(raw).hexdigest(),
              sampling_nm=grid.tolist(),spectra=output)
with Path(sys.argv[1]).open('x',encoding='utf-8') as out:
    json.dump(report,out,sort_keys=True,allow_nan=False)