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
NODE = Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\node\bin\node.exe')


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
        return {'action': 'ACQUIRE', 'claimSha256': '2'*64, 'sessionNonce': '9'*32}

    def bind(self, authority, acquired):
        return authority.read()['operation'] == 'BKL046_MARS_ZTF_ORIENTATION_ONLY'


def run(stage, state, work, command, executable, scenario):
    from controller_dispatch import _run

    scope = _run.__globals__
    processes = []
    observe = scope['observe_spawn']

    def observe_and_track(child):
        processes.append(child)
        return observe(child)

    scope['observe_spawn'] = observe_and_track
    original = [sys.executable, '-I', '-S', '-B', str(HERE / 'testimone.py'), str(stage), str(state), str(executable),
                str(NODE), scenario]
    result = None
    try:
        result = _run(guardian_argv=command, parent_argv=original, state=state, work_base=work, controller_claim=Claim(),
                      dispatch=lambda authority, handoff: {'subjectSha256': '4'*64, 'request': 'fixture-gui',
                                                           'nonce': '5'*32, 'liveToken': '6'*64},
                      preflight=lambda: True, seconds=20, require_permit=True, process_custody=track)
    except ValueError as error:
        if scenario not in {'corrupted', 'altered-script'} or str(error) != 'ZTF_RELEASE_GUARDIAN_REPLY':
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
    if scenario in {'corrupted', 'altered-script'}:
        assert result is None and (state / 'active.json').is_file() and not list(state.glob('*-released.json'))
        assert len(processes) == 2 and processes[1].returncode == 19
        [attempt] = work.iterdir()
        assert (attempt / 'fixture-signature-refused.txt').read_bytes() == {'corrupted': b'MARS_AUTH_SIGNATURE', 'altered-script': b'ZTF_ORIENTATION_CLOSE_OBSERVATION'}[scenario]
        assert not (attempt / 'orientation-exit-release.json').exists()
        return
    attempt = work / result['reservation']
    evidence = (attempt / 'orientation-exit-release.json').read_bytes()
    frame = (attempt / 'orientation-original-window.png').read_bytes()
    proof = json.loads(evidence)['proof']
    assert sha((attempt / 'fixture-assembled.js').read_bytes()) == proof['scriptSha256']
    from ricevuta_orientamento import RESULT
    observation = json.loads((attempt / RESULT).read_bytes())
    assert observation['scriptSha256'] == proof['scriptSha256']
    assert sha(evidence) == result['exitEvidenceSha256'] and sha(frame) == proof['screenshotSha256']
    assert frame.startswith(b'\x89PNG\r\n\x1a\n') and proof['originalHandleVerified'] and proof['windowGone']
    assert len(json.loads((attempt / 'orientation-release-permit.json').read_bytes())['signature']) == 88
    assert result['activeAbsent'] and result['originalRecordsVerified']
    receipt = state / f"{result['reservation']}-released.json"
    assert sha(receipt.read_bytes()) == result['releaseSha256'] and not (state / 'active.json').exists()


def main():
    witness = pinned('BKL046-MARS-V9-Ciclo-Nuovo-Guardiano-20261209/collauda.py',
                     'c06ec701cb9fa10adf5a4823f1e9dc8658ba9728442a5d7d5ffeee9f1bf65221')
    source = ROOT / 'BKL046-051-Common-F06-Custody-Rebind-20261209' / 'pacchetto' / 'coordinator.py'
    assert sha(source.read_bytes()) == witness['PIN']
    guardian = runpy.run_path(str(source))
    assert sha(NODE.read_bytes()) == 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'
    executable = ROOT / 'BKL046-BN-testimone-UI-v612' / 'Witness.exe'
    with TemporaryDirectory(prefix='mars-gui-', dir=HERE) as name:
        base = Path(name)
        stage = base / 'package'
        from prepara import build
        pin = build(stage)
        manifest = (stage / 'manifest-scm.json').read_bytes()
        retained = HERE / 'manifest-candidato.json'
        if retained.exists():
            assert retained.read_bytes() == manifest
        else:
            with retained.open('xb') as stream:
                stream.write(manifest)
        loader = runpy.run_path(str(stage / 'carica_scm.py'))
        with loader['open_package'](stage, pin, expose_guard=True) as (count, check):
            assert count == 59 and check()
            fixture = base / 'fixture-ntfs'
            fixture.mkdir()
            for scenario in ('valid', 'corrupted', 'altered-script'):
                with TemporaryDirectory(prefix='DSG-new-r4-', dir=fixture) as test:
                    with TemporaryDirectory(prefix='DSG-MARS-UI-fixture-', dir='O:/') as output:
                        state = Path(test) / 'state'
                        current, _ = witness['prepare_fixture'](state, guardian)
                        command = [*witness['ARGV'], witness['GUARDIAN'], str(source), witness['PIN'], str(state), current]
                        run(stage, state, Path(output), command, executable, scenario)
    return {'schema': 'DSG_MARS_V9_ASSEMBLED_PROBE_SIGNED_WINDOW_FIXTURE_V1', 'candidateManifestSha256': pin,
            'realWindowBoundToOriginalProcess': True, 'realPrintWindowCaptureVerified': True,
            'realWmCloseAndExitVerified': True, 'fixtureR4ReleaseReceiptVerified': True,
            'realEd25519PermitsVerifiedAgainstFixtureKeys': True, 'corruptedSignatureRetainedReservation': True,
            'actualAssemblyBoundToRelease': True, 'alteredObservationScriptRetainedReservation': True,
            'astronomicalInputsSimulated': True, 'productionAdmissionRequested': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    print(json.dumps(main(), sort_keys=True))
