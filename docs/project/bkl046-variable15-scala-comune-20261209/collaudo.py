"""Verify the entry point with and without a separate receipt."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
VERIFY = HERE / 'verifica.py'


def invoke(*args):
    return subprocess.run([sys.executable,'-I','-S','-B',str(VERIFY),*args],
                          capture_output=True,timeout=20,check=False)


def main():
    embedded = invoke()
    assert embedded.returncode == 0, embedded.stderr
    result = json.loads(embedded.stdout)
    assert result['builtInSyntheticInput'] and result['alignedFullCellsPerCase'] == 9
    assert result['coarseCases'] == 24 and not result['nativeCustodyVerified']
    assert min(result['minimumPairwiseProjectiveDiscriminationAfterAggregation'].values()) > 1e-6
    assert invoke().stdout == embedded.stdout
    module = runpy.run_path(str(VERIFY))
    module['exact'](module['VERIFIER'],'99909d49dd191a2c5c7e1294dd479f237d924c4120a72206e0641552663f05d3')
    helper = runpy.run_path(str(module['VERIFIER']))
    synthetic = helper['synthetic'](helper['oracle'](module['PREDICTIONS']))
    with TemporaryDirectory(prefix='dsg-cfa-matched-scale-') as name:
        receipt = Path(name) / 'receipt.json'
        raw = json.dumps(synthetic,sort_keys=True).encode()
        receipt.write_bytes(raw)
        digest = sha256(raw).hexdigest()
        external = invoke(str(receipt),digest)
        assert external.returncode == 0, external.stderr
        replay = json.loads(external.stdout)
        assert replay == {**result,'builtInSyntheticInput':False,'comparedReceiptSha256':digest}
        assert not replay['nativeCustodyVerified']
        refused = invoke(str(receipt),'0'*64)
        assert refused.returncode != 0 and b'Input differs' in refused.stderr
        synthetic['cases'].pop()
        broken = json.dumps(synthetic,sort_keys=True).encode()
        receipt.write_bytes(broken)
        incomplete = invoke(str(receipt),sha256(broken).hexdigest())
        assert incomplete.returncode != 0 and b'INCOMPLETE_CASES' in incomplete.stderr
    print(json.dumps({'repeatable': True, 'externalSyntheticReceipt': True, 'wrongShaRejected':True,
        'incompleteReceiptRejected':True,'nativeExecutions':0},sort_keys=True))


if __name__ == '__main__':
    main()
