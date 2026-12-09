"""Exercise the candidate controller from a real Windows window to its R4 release."""

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(relative, digest):
    file = ROOT / relative
    assert sha(file.read_bytes()) == digest, relative
    return runpy.run_path(str(file))


@contextmanager
def track(parent, guardian, authority):
    assert authority.read()['originalParentPid'] == parent.pid and guardian.poll() is None
    yield


class Claim:
    def acquire(self):
        return {'action': 'ACQUIRE', 'claimSha256': '2'*64, 'sessionNonce': 'fixture'}

    def bind(self, authority, acquired):
        return authority.read()['operation'] == 'BKL046_MARS_ZTF_ORIENTATION_ONLY'


def run(stage, state, work, command, executable):
    from controller_dispatch import _run

    scope = _run.__globals__
    processes = []
    observe = scope['observe_spawn']

    def observe_and_track(child):
        processes.append(child)
        return observe(child)

    scope['observe_spawn'] = observe_and_track
    original = [sys.executable, '-I', '-S', '-B', str(HERE / 'testimone.py'), str(stage), str(state), str(executable)]
    try:
        result = _run(guardian_argv=command, parent_argv=original, state=state, work_base=work, controller_claim=Claim(),
                      dispatch=lambda authority, handoff: {'subjectSha256': '4'*64, 'request': 'fixture-gui',
                                                           'nonce': '5'*32, 'liveToken': '6'*64},
                      preflight=lambda: True, seconds=20, require_permit=True, process_custody=track)
    except Exception:
        for child in processes:
            if child.poll() is not None:
                print(child.stderr.read().decode('utf-8', 'replace'), file=sys.stderr, end='')
        raise
    finally:
        scope['observe_spawn'] = observe
        for child in reversed(processes):
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
            finally:
                child.stdout.close()
                child.stderr.close()
    attempt = work / result['reservation']
    evidence = (attempt / 'orientation-exit-release.json').read_bytes()
    frame = (attempt / 'orientation-original-window.png').read_bytes()
    proof = json.loads(evidence)['proof']
    assert sha(evidence) == result['exitEvidenceSha256'] and sha(frame) == proof['screenshotSha256']
    assert frame.startswith(b'\x89PNG\r\n\x1a\n') and proof['originalHandleVerified'] and proof['windowGone']
    assert result['activeAbsent'] and result['originalRecordsVerified']
    receipt = state / f"{result['reservation']}-released.json"
    assert sha(receipt.read_bytes()) == result['releaseSha256'] and not (state / 'active.json').exists()


def main():
    witness = pinned('BKL046-MARS-V9-Ciclo-Nuovo-Guardiano-20261209/collauda.py',
                     'c06ec701cb9fa10adf5a4823f1e9dc8658ba9728442a5d7d5ffeee9f1bf65221')
    builder = pinned('BKL046-MARS-V9-Ingresso-R4-Correzione-20261209/collaudo.py',
                     '3347f6950612e37afe573c6402ecd0f20624a64b53a014e6f128c952435c9979')
    source = ROOT / 'BKL046-051-Common-F06-Custody-Rebind-20261209' / 'pacchetto' / 'coordinator.py'
    assert sha(source.read_bytes()) == witness['PIN']
    guardian = runpy.run_path(str(source))
    executable = ROOT / 'BKL046-BN-testimone-UI-v612' / 'Witness.exe'
    with TemporaryDirectory(prefix='mars-gui-', dir=HERE) as name:
        base = Path(name)
        stage = base / 'package'
        pin = builder['build_stage'](stage)
        assert pin == '15af25d51703f750b28e68f3f3ab44fb8f1c4bbb5422da6d1db5f9707306c510'
        loader = runpy.run_path(str(stage / 'carica_scm.py'))
        with loader['open_package'](stage, pin, expose_guard=True) as (count, check):
            assert count == 59 and check()
            fixture = base / 'fixture-ntfs'
            fixture.mkdir()
            with TemporaryDirectory(prefix='DSG-new-r4-', dir=fixture) as test:
                with TemporaryDirectory(prefix='DSG-MARS-UI-fixture-', dir='O:/') as output:
                    state = Path(test) / 'state'
                    current, _ = witness['prepare_fixture'](state, guardian)
                    command = [*witness['ARGV'], witness['GUARDIAN'], str(source), witness['PIN'], str(state), current]
                    run(stage, state, Path(output), command, executable)
    return {'schema': 'DSG_MARS_V9_R4_REAL_WINDOW_FIXTURE_V1', 'candidateManifestSha256': pin,
            'realWindowBoundToOriginalProcess': True, 'realPrintWindowCaptureVerified': True,
            'realWmCloseAndExitVerified': True, 'fixtureR4ReleaseReceiptVerified': True,
            'astronomicalAndSigningInputsSimulated': True, 'productionAdmissionRequested': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
