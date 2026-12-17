"""Exercise the candidate MARS controller without launching PixInsight or SCM."""

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
OLD = WORKSPACE / 'BKL046-MARS-V9-Ingresso-R4-Piano-V2-20261209' / 'replica-v2'
COMMON = WORKSPACE / 'BKL046-051-Common-F06-Custody-Rebind-20261209' / 'pacchetto'
R4 = WORKSPACE / 'BKL046-051-R4-Pubblicazione-Ripresa-20261209' / 'replica-pubblicazione-8BGZR9'
MARS = WORKSPACE / 'BKL046-MARS-V9-Controller-CURRENT-R4-20261209' / 'fixture' / 'proposal.json'
RUNTIME = r'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
EXIT_ZERO = '1' * 64


def sha(raw):
    return sha256(raw).hexdigest()


def reject(run, expected):
    try:
        run()
    except ValueError as error:
        if str(error) != 'MARS_CONTROLLER_R4_' + expected:
            raise
    else:
        raise AssertionError(expected)


def build_stage(stage):
    raw = (OLD / 'manifest-scm.json').read_bytes()
    assert sha(raw) == 'f8558e2e31c69abbb20a08ea2ee5e0fef9a25801b947fbc6947160337cceecd6'
    manifest = json.loads(raw)
    (stage / 'probe').mkdir(parents=True)
    for row in manifest['files']:
        leaf = Path(row['file'])
        source = (OLD / leaf).read_bytes()
        assert sha(source) == row['sha256'] and len(source) == row['bytes']
        data = (HERE / leaf.name).read_bytes() if leaf.name in {'controller_dispatch.py','r4_binding.py'} else source
        (stage / leaf).write_bytes(data)
        row.update(sha256=sha(data), bytes=len(data))
    manifest_raw = json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
    (stage / 'manifest-scm.json').write_bytes(manifest_raw)
    loader = (OLD / 'carica_scm.py').read_bytes()
    assert sha(loader) == 'cca0e926f0c083d189cee3b3ab55bcb7ebc2576293d638515a02f839cb8245b8'
    (stage / 'carica_scm.py').write_bytes(loader)
    return sha(manifest_raw)


def checks_for_binding(root):
    ops = runpy.run_path(str(HERE / 'r4_binding.py'))
    canon = ops['canonical']
    root.mkdir()
    for leaf in ('CURRENT.json', 'MANIFEST-R4.json', 'coordinator.py', 'original-parent-adapter.cjs',
                 'COMMON-SUBJECT.json', 'COMMON-ARB.json', 'COMMON-RQ.json'):
        (root / leaf).write_bytes((R4 / 'radice' / leaf).read_bytes())
    policy = (R4 / 'valore-virtuale-registry.json').read_bytes()
    proposal = json.loads(MARS.read_bytes())
    proposal.update(currentSha256=sha((root / 'CURRENT.json').read_bytes()), machinePolicySha256=sha(policy),
                    commonSubjectSha256=sha((root / 'COMMON-SUBJECT.json').read_bytes()),
                    f06SubjectSha256=json.loads((root / 'COMMON-SUBJECT.json').read_bytes())['f06SubjectSha256'])
    command = [RUNTIME, '-I', '-S', '-B', str(ops['CANONICAL'] / 'coordinator.py'), '--milestone', 'BKL-046',
               '--operation', ops['OPERATION'], '--guardian', '--identity-v2', '--registry-current-sha256',
               proposal['currentSha256']]
    proposal['argvSha256'] = sha(canon(command))

    def run(record=proposal, registry=policy):
        raw = canon(record)
        return ops['verified_command'](RUNTIME, raw, sha(raw), root, read_policy=lambda: registry)

    assert run() == command
    reject(lambda: run(registry=policy+b' '), 'MACHINE_POLICY_PIN')
    other_policy = canon(dict(json.loads(policy), currentSha256='0'*64))
    reject(lambda: run(dict(proposal, machinePolicySha256=sha(other_policy)), other_policy), 'MACHINE_POLICY_SCOPE')
    for member, error in (('COMMON-SUBJECT.json', 'COMMON_SUBJECT_PIN'), ('COMMON-RQ.json', 'COMMON_REVIEW_PIN')):
        file = root / member
        original = file.read_bytes()
        file.write_bytes(original+b' ')
        reject(run, error)
        file.write_bytes(original)
    assert run() == command


def run_controller(root, output, controller):
    guardian_case = runpy.run_path(str(WORKSPACE / 'BKL046-MARS-V9-Ciclo-Nuovo-Guardiano-20261209' / 'collauda.py'))
    guardian = runpy.run_path(str(COMMON / 'coordinator.py'))
    assert sha((COMMON / 'coordinator.py').read_bytes()) == guardian_case['PIN']
    state = root / 'state'
    current_pin, _ = guardian_case['prepare_fixture'](state, guardian)
    command = [*guardian_case['ARGV'], guardian_case['GUARDIAN'], str(COMMON / 'coordinator.py'),
               guardian_case['PIN'], str(state), current_pin]
    # A Python parent receives the real handoff and returns a fixture-only acknowledgment.
    witness = 'import sys,json; a=json.loads(sys.stdin.readline()); assert a["schema"]=="ZTF_R4_PARENT_HANDOFF_V1"; print(json.dumps({"evidenceSha256":"'+EXIT_ZERO+'","originalExitVerified":True}),flush=True)'
    parent = [sys.executable, '-I', '-S', '-B', '-c', witness]
    scope = controller.__globals__
    spawned = []
    observe = scope['observe_spawn']

    def observe_and_track(child):
        spawned.append(child)
        return observe(child)

    class Claim:
        def acquire(self):
            return {'action': 'ACQUIRE', 'claimSha256': '2'*64, 'sessionNonce': 'fixture'}

        def bind(self, authority, acquired):
            return authority.read()['operation'] == scope['OPERATION']

    class FixtureRelease:
        def __init__(self, **arguments):
            self.arguments = arguments

        def commit(self, file, digest):
            assert digest == EXIT_ZERO
            assert file.parent.name == json.loads((state/'active.json').read_bytes())['reservation']
            return 'REACHED_RELEASE_BOUNDARY'

    @contextmanager
    def track_processes(*processes):
        assert len(processes) == 3
        yield

    scope['observe_spawn'] = observe_and_track
    scope['OrientationRelease'] = FixtureRelease
    try:
        outcome = controller(guardian_argv=command, parent_argv=parent, state=state, work_base=output,
                             controller_claim=Claim(), dispatch=lambda authority, handoff: True,
                             preflight=lambda: True, seconds=10, process_custody=track_processes)
        assert outcome == 'REACHED_RELEASE_BOUNDARY' and len(spawned) == 2
    finally:
        for child in reversed(spawned):
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
    assert (state/'active.json').is_file() and not list(state.glob('*-released.json'))


def main():
    with TemporaryDirectory(prefix='mars-binding-', dir=HERE) as name:
        base = Path(name)
        checks_for_binding(base / 'bound')
        stage = base / 'package'
        manifest_pin = build_stage(stage)
        loader = runpy.run_path(str(stage / 'carica_scm.py'))
        with loader['open_package'](stage, manifest_pin, expose_guard=True) as (count, verify):
            assert count == 59 and verify()
            from controller_dispatch import _run
            old_path = OLD / 'probe' / 'controller_dispatch.py'
            assert sha(old_path.read_bytes()) == '37a873da3db395725e24a587d29bc253d1181b75b7b036efe8266cd4f5e252df'
            old = runpy.run_path(str(old_path))['_run']
            fixture = base / 'fixture-ntfs'
            fixture.mkdir()
            for mode in (old, _run):
                with TemporaryDirectory(prefix='DSG-new-r4-', dir=fixture) as controller:
                    with TemporaryDirectory(prefix='DSG-MARS-v9-collaudo-', dir='O:/') as output:
                        if mode is old:
                            try:
                                run_controller(Path(controller), Path(output), mode)
                            except NameError as error:
                                assert error.name == 'sha256'
                            else:
                                raise AssertionError('Expected missing sha256 in predecessor')
                        else:
                            run_controller(Path(controller), Path(output), mode)
        manifest = (stage / 'manifest-scm.json').read_bytes()
        retained = HERE / 'manifest-candidato.json'
        if retained.exists():
            assert retained.read_bytes() == manifest
        else:
            with retained.open('xb') as stream:
                stream.write(manifest)
    return {'packageMembers': 59, 'manifestSha256': manifest_pin, 'commonReviewAndPolicyBound': True,
            'tamperedCasesRejected': 4, 'previousMissingSha256Reproduced': True,
            'actualControllerReachedReleaseBoundary': True,
            'realGuardianAndPythonWitness': True, 'fixtureReservationRetained': True,
            'serviceStarted': False, 'nativeAdmissionRequested': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
