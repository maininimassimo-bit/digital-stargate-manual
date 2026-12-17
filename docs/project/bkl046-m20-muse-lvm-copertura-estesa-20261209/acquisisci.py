"""Fetch one small public ESO cutout per eligible footprint, ranked by aperture clearance."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote, urlencode

from astropy.io import fits


def acquire(out, cube, anchor):
    query = urlencode({'ID':f'ivo://eso.org/ID?{cube}',
                       'CIRCLE':f"{anchor['ra']:.10f} {anchor['dec']:.10f} 0.006",
                       'BAND':'6.53E-7 6.60E-7'}, quote_via=quote)
    url = 'https://dataportal.eso.org/dataPortal/soda/sync?' + query
    name = f"fibra-{anchor['fiber']}.fits"
    target, header = out/name, out/f"{name}.http"
    if target.exists() or header.exists():
        raise ValueError(f'Cutout name already exists: {name}')
    call = subprocess.run(['curl.exe','--silent','--show-error','--fail','--location','--max-time','90',
                           '--max-filesize','48000000','--output',str(target),'--dump-header',str(header),url],
                          capture_output=True,text=True,timeout=95)
    row={'cube':cube, 'fiber':anchor['fiber'],'url':url,'file':name,'curlExit':call.returncode}
    if call.returncode:
        return dict(row,usable=False,error=call.stderr.strip())
    try:
        with fits.open(target,memmap=True) as hdus:
            data, stat = hdus['DATA'],hdus['STAT']
            if hdus[0].header['ARCFILE'] != cube+'.fits' or data.shape != stat.shape or len(data.shape) != 3:
                raise ValueError('Returned cube identity or extensions differ')
            shape = data.shape
        with target.open('rb') as stream:
            digest=file_digest(stream,'sha256').hexdigest()
        return dict(row,usable=True,shape=shape,bytes=target.stat().st_size,sha256=digest)
    except (OSError,ValueError,KeyError) as error:
        return dict(row,usable=False,error=str(error))


def main(inventory, out, prior=None):
    rows=json.loads(inventory.read_bytes())['museFootprints']
    matches=[(row['cube'],max(row['fullyContained'],key=lambda item:item['clearanceArcsec']))
             for row in rows if row['fullyContained']]
    if len(matches) != 6 or len({anchor['fiber'] for _,anchor in matches}) != 6:
        raise ValueError('Unverified sample selection')
    if prior is not None:
        attempts=json.loads(prior.read_bytes())
        assert [(row['cube'],row['fiber']) for row in attempts]==[(cube,anchor['fiber']) for cube,anchor in matches]
        matches=[pair for pair,row in zip(matches,attempts,strict=True) if not row['usable']]
        if not matches:
            raise ValueError('No failed cutouts to retry')
    out.mkdir()
    with ThreadPoolExecutor(max_workers=3) as executor:
        report=list(executor.map(lambda pair:acquire(out,*pair),matches))
    (out/'acquisizione.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(report,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
