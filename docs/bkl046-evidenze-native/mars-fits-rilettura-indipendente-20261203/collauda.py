from hashlib import sha256
from pathlib import Path
import contextlib
import io
import json
import runpy
import subprocess
import sys
import tempfile

runtime, verifier, root = sys.argv[1:]
sys.path.insert(0, runtime)
import astropy
from astropy.io import fits
import numpy as np

original = Path(root) / 'testimone.fits'
original_raw = original.read_bytes()
pin = '0472464fe66211c5b4285fe34223979010b88660c6c77fd0f0925fcd8e123391'
digest = lambda raw: sha256(raw).hexdigest()
assert digest(original_raw) == pin
with fits.open(io.BytesIO(original_raw), memmap=False) as stack:
    image, header = stack[0].data.copy(), stack[0].header.copy()
for key in ('CHECKSUM', 'DATASUM'):
    del header[key]

def write_variant(file, data, cards, checksum=True):
    hdu = fits.PrimaryHDU(data=data, header=cards)
    hdu.header['HISTORY'] = 'Independent writer control'
    if checksum:
        hdu.add_checksum(when='Independent FITS readback audit')
    hdu.writeto(file)

def check(file, error=None, output_pin=None):
    raw = file.read_bytes()
    proc = subprocess.run([sys.executable,'-I','-B','-S', verifier, runtime, 'readback', root,
                           str(file), output_pin or digest(raw), pin], capture_output=True, text=True, timeout=40)
    if error is None:
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)['result']
    assert proc.returncode != 0 and proc.stderr.splitlines()[-1].endswith('MARS_FORMAT_'+error), proc.stderr
    return 'MARS_FORMAT_'+error

with tempfile.TemporaryDirectory(prefix='dsg-mars-fits-') as name:
    scratch = Path(name)
    good = scratch/'equivalent.fits'
    write_variant(good, image, header)
    output = check(good)
    assert output['sha256'] != pin and output['shape'] == [11,17]
    bad = scratch/'no-checksums.fits'
    write_variant(bad, image, header, checksum=False)
    cases = {'writerMissingChecksums': check(bad,'CHECKSUM_MISSING'),
             'wrongReceiptDigest': check(good,'OUTPUT_PIN',pin)}
    changed = header.copy()
    changed['CRPIX1'] += 1e-4
    shifted = scratch/'shifted.fits'
    write_variant(shifted, image, changed)
    cases['smallWcsShiftWithValidChecksum'] = check(shifted,'WCS_DRIFT')
    different = image.copy()
    different[8,13] = np.nextafter(different[8,13], np.float32(np.inf))
    data = scratch/'pixel.fits'
    write_variant(data, different, header)
    cases['oneFloat32UlpWithValidChecksum'] = check(data,'PIXEL_DRIFT')

assert original.read_bytes() == original_raw
print(json.dumps(dict(schema='BKL046_MARS_FITS_INDEPENDENT_WRITER_READBACK_V1',
    python=tuple(sys.version_info[:3]), astropy=astropy.__version__, numpy=np.__version__,
    originalSha256=pin, independentWriter=output, negatives=cases,
    nativeAdmissionRequested=False, pixInsightStarted=False, scientificClosures=0), indent=2))
