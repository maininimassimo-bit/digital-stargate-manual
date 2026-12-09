"""Exercise the complete MARS v9 release with real fixture processes and NTFS."""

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
SOURCE = ROOT / 'BKL046-051-Common-F06-Custody-Rebind-20261209' / 'pacchetto' / 'coordinator.py'
RUNTIME_TEST = 'BKL046-MARS-V9-Ciclo-Nuovo-Guardiano-20261209/collauda.py'
STAGE_TEST = 'BKL046-MARS-V9-Ingresso-R4-Correzione-20261209/collaudo.py'
CASES = {'valid': None, 'changed_frame': 'ZTF_ORIENTATION_RELEASE_FRAME', 'nonzero_exit': 'ZTF_RELEASE_PARENT_FAILED'}


def sha(raw):
    return sha256(raw).hexdigest()


def pinned_module(relative, digest):
    file = ROOT / relative
    assert sha(file.read_bytes()) == digest, relative
    return runpy.run_path(str(file))


class Claim:
    def acquire(self):
        return {'action': 'ACQUIRE', 'claimSha256': '2'*64, 'sessionNonce': 'fixture'}

    def bind(self, authority, acquired):
        return authority.read()['operation'] == 'BKL046_MARS_ZTF_ORIENTATION_ONLY'


def run_case(stage, state, work, commands, scenario, expected):
    from controller_dispatch import _run

    parent = [sys.executable, '-I', '-S', '-B', str(HERE / 'testimone.py'), str(stage), scenario]
    controller_scope = _run.__globals__
    observe = controller_scope['observe_spawn']
    spawned = []

    def track(child):
        spawned.append(child)
        return observe(child)

    @contextmanager
    def retain(parent_process, guardian_process, authority):
        assert [guardian_process, parent_process] == spawned
        assert authority.read()['originalParentPid'] == parent_process.pid
        yield

    def dispatch(authority, handoff):
        assert authority.read() == handoff['admission']
        return {'subjectSha256': '4'*64, 'request': 'fixture-orientation', 'nonce': '5'*32, 'liveToken': '6'*64}

    controller_scope['observe_spawn'] = track
    try:
        try:
            result = _run(guardian_argv=commands, parent_argv=parent, state=state, work_base=work,
                          controller_claim=Claim(), dispatch=dispatch, preflight=lambda: True,
                          seconds=12, require_permit=True, process_custody=retain)
        except ValueError as error:
            if expected is None or str(error) != expected:
                raise
            result = None
        else:
            assert expected is None, scenario
    finally:
        controller_scope['observe_spawn'] = observe
        for child in reversed(spawned):
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
            finally:
                child.stdout.close()
                child.stderr.close()

    assert len(spawned) == 2
    active = state / 'active.json'
    released = list(state.glob('*-released.json'))
    if result is None:
        assert active.is_file() and not released
    else:
        assert result['activeAbsent'] and result['originalRecordsVerified']
        assert not active.exists() and len(released) == 1
        assert result['releaseSha256'] == sha(released[0].read_bytes())
        registered = json.loads(released[0].read_bytes())
        assert registered['parentExitCode'] == 0
        assert registered['reservation'] == result['reservation']
    return {'receiptWritten': bool(released), 'reservationRetained': active.exists(),
            'pythonParentExitCode': spawned[1].returncode, 'failureExpected': expected}


def main():
    witness = pinned_module(RUNTIME_TEST, 'c06ec701cb9fa10adf5a4823f1e9dc8658ba9728442a5d7d5ffeee9f1bf65221')
    builder = pinned_module(STAGE_TEST, '3347f6950612e37afe573c6402ecd0f20624a64b53a014e6f128c952435c9979')
    assert sha(SOURCE.read_bytes()) == witness['PIN']
    guardian = runpy.run_path(str(SOURCE))
    with TemporaryDirectory(prefix='mars-release-', dir=HERE) as name:
        base = Path(name)
        stage = base / 'package'
        pin = builder['build_stage'](stage)
        assert pin == '15af25d51703f750b28e68f3f3ab44fb8f1c4bbb5422da6d1db5f9707306c510'
        loader = runpy.run_path(str(stage / 'carica_scm.py'))
        with loader['open_package'](stage, pin, expose_guard=True) as (count, check):
            assert count == 59 and check()
            fixture = base / 'fixture-ntfs'
            fixture.mkdir()
            cases = {}
            for name, expected in CASES.items():
                with TemporaryDirectory(prefix='DSG-new-r4-', dir=fixture) as controller:
                    with TemporaryDirectory(prefix='DSG-R4-release-fixture-', dir='O:/') as output:
                        state = Path(controller) / 'state'
                        current_pin, _ = witness['prepare_fixture'](state, guardian)
                        command = [*witness['ARGV'], witness['GUARDIAN'], str(SOURCE), witness['PIN'], str(state), current_pin]
                        cases[name] = run_case(stage, state, Path(output), command, name, expected)
    return {'schema': 'DSG_MARS_V9_R4_RELEASE_CONTROLLER_FIXTURE_V1', 'cases': cases,
            'realControllerAndReleaseMethods': True, 'realGuardianAndPythonWitness': True,
            'windowEvidenceAndPermitSimulated': True, 'nativeAdmissionRequested': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
