"""Run the assembled orientation entry over pinned FITS and a PJSR model."""

from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from astropy.io import fits
from astropy.wcs import WCS


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILDER = ROOT / 'BKL046-MARS-V9-Ingresso-R4-Correzione-20261209' / 'collaudo.py'
SDK = Path(r'C:\Program Files\PixInsight\include\pjsr\CryptographicHash.jsh')
CHANGED = ('ammissione.js', 'sonda-orientamento.js', 'ponte_ricevuta.js', 'assembla.py')


def sha(raw):
    return sha256(raw).hexdigest()


def views(frames, modes, pixels):
    result = {}
    for field in frames.values():
        ref = field['reference']
        file = Path(field['inputFits'])
        raw = file.read_bytes()
        assert sha(raw) == field['inputFitsSha256'] == ref['input']['sha256'] and len(raw) == ref['input']['byteLength']
        samples, world = {}, {}
        with fits.open(BytesIO(raw), memmap=False) as image:
            [hdu] = image
            width, height = ref['width'], ref['height']
            assert hdu.data.shape == (height, width)
            wcs = WCS(hdu.header)
            for x0, y0, value, _, _ in ref['sentinels']:
                assert float(hdu.data[y0,x0]) == value
                for mode in modes:
                    x, y = pixels(x0,y0,width,height,mode)
                    samples[f'{x},{y}'] = float(hdu.data[y,x])
                    for offset in (0, .5):
                        rx, ry = x+offset, y+offset
                        ra, dec = wcs.all_pix2world([[rx, ry]], 0)[0]
                        world[f'{rx},{ry}'] = [float(ra) % 360, float(dec)]
        result[field['inputFits']] = {'width': width, 'height': height, 'samples': samples, 'world': world}
    return result


def stage(base):
    assert sha(BUILDER.read_bytes()) == '3347f6950612e37afe573c6402ecd0f20624a64b53a014e6f128c952435c9979'
    builder = runpy.run_path(str(BUILDER))
    candidate = base / 'package'
    previous_pin = builder['build_stage'](candidate)
    assert previous_pin == '15af25d51703f750b28e68f3f3ab44fb8f1c4bbb5422da6d1db5f9707306c510'
    return candidate


def main(node):
    sdk = SDK.read_bytes()
    assert sha(sdk) == '6ae45066101ac8480ee90bc405e46157837ee4882b3ddd99ed741f79939d5ee9'
    assert any(line.split()[:3] == [b'#define', b'CryptographicHash_SHA256', b'256'] for line in sdk.splitlines())
    with TemporaryDirectory(prefix='mars-hash-entry-', dir=HERE) as name:
        package = stage(Path(name))
        probe = package / 'probe'
        sys.path.insert(0, str(probe))
        try:
            from conferma import PIPE_PREFIX
            from ricevuta_orientamento import endpoint_for
            from verifica import FIELDS, MODES, OPERATION, frames, pixels, verify_observations

            reservation = '12345678-1234-4234-8234-123456789abc'
            nonce = '9'*32
            token = '8'*64
            scope = {'operation': OPERATION, 'request': 'fixture-hash', 'reservation': reservation,
                     'session': 2, 'subjectSha256': '3'*64}
            profile = {'reservation': reservation, 'slot': 2, 'configDirectory': 'C:/Fixture/MARS'}
            endpoint = PIPE_PREFIX + sha(b'BKL046-ZTF-LIVE-R4:' + nonce.encode())[:32]
            config = {'scope': scope, 'nonce': nonce, 'live_pin': {'endpoint': endpoint, 'tokenSha256': sha(token.encode())},
                      'native_profile': profile}
            entries = views(frames(), MODES, pixels)

            def execute(script, static, bad_token=False):
                data = {'script': b64encode(script).decode(), 'scope': scope, 'profile': profile, 'views': entries,
                        'liveEndpoint': endpoint, 'receiptEndpoint': endpoint_for(nonce), 'token': '7'*64 if bad_token else token,
                        'exposeStaticEnum': static}
                result = subprocess.run([str(node), str(HERE / 'esegui.cjs')], input=json.dumps(data).encode(),
                                        capture_output=True, timeout=30, check=True)
                return json.loads(result.stdout)

            historical, _ = runpy.run_path(str(probe / 'assembla.py'))['assemble'](**config)
            old_without_enum = execute(historical, False)
            assert 'FIXTURE_SHA256_SELECTOR' in old_without_enum['reason'] and old_without_enum['check']['imageOpens'] == 0
            old_control = execute(historical, True)
            assert old_control['reason'] is None and len(old_control['evidence']) == 9
            for leaf in CHANGED:
                (probe / leaf).write_bytes((HERE / leaf).read_bytes())
            candidate, pin = runpy.run_path(str(probe / 'assembla.py'))['assemble'](**config)
            assert sha(candidate) == pin and candidate != historical
            numeric = execute(candidate, False)
            assert numeric == execute(candidate, True) == old_control
            check = numeric['check']
            assert check['imageOpens'] == check['imageCloses'] == check['pipeCloses'] == 2 and check['reads'] == 4
            report = {'schema': 'BKL046_ZTF_ORIENTATION_OBSERVATIONS_V1', 'scope': scope, 'pid': 4321, 'fields': {}}
            readings, complete = numeric['evidence'][:-1], numeric['evidence'][-1]
            assert [row['field'] for row in readings] == [field for field in FIELDS for _ in MODES]
            for row in readings:
                facts = {key: row[key] for key in ('width', 'height', 'input')}
                report['fields'].setdefault(row['field'], dict(facts, modes={}))['modes'][row['mode']] = row['samples']
            assert complete['pid'] == report['pid'] and complete['scope'] == scope
            selected = verify_observations(report, expected_scope=scope, expected_pid=4321, max_arcsec=.05)
            assert all(row['transform'] == 'direct' and row['pixelCenterOffset'] == 0 for row in selected.values())
            invalid = execute(candidate, False, bad_token=True)
            assert invalid['reason'] == 'ZTF_ORIENTATION_NATIVE_GUARD' and invalid['check']['imageOpens'] == 0
        finally:
            sys.path.remove(str(probe))
    return {'schema': 'DSG_MARS_V9_ASSEMBLED_SHA256_OFFLINE_V1', 'sdkHeaderSha256': sha(sdk),
            'candidateEntrySha256ForFixture': pin, 'frozenFitsRehashed': 2, 'receiptFrames': 9, 'selected': selected,
            'staticFreeRuntimeFixturePass': True, 'historicalStaticDependencyReproduced': True,
            'badAdmissionTokenRejectedBeforeInput': True, 'pjsrAndPipesSimulated': True,
            'productionAdmissionRequested': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True))
