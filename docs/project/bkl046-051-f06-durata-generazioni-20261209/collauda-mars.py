"""Exercise the MARS dispatch preflight with the new common draft and F06 subject."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
COMMON = HERE.parent / 'BKL046-051-R4-Descrittori-Generazioni-20261209/finali'
PIN = '2c3c65e47fea06a86bdf2e6acbc0559d6e87469d1c4473c950880625b7e1bd76'


def sha(raw):
    return sha256(raw).hexdigest()


def expect(check, name):
    try:
        check()
    except ValueError as error:
        if str(error) != 'MARS_CONTROLLER_R4_' + name:
            raise
    else:
        raise AssertionError(name)


def main(f06_subject):
    module = HERE.parent / 'BKL046-051-Client-R4-Generazioni-20261209/finali/MARS/r4_binding.py'
    assert sha(module.read_bytes()) == '843b14d5891a875989c55e3c6a5cb2bbf288529ca0a1f89e6a7e41f7246103b8'
    source = runpy.run_path(str(module))
    canonical, run = source['canonical'], source['verified_command']
    root, state = source['CANONICAL'], source['STATE']
    python = str(Path(sys.executable).resolve())
    python_sha = sha(Path(python).read_bytes())
    common_subject = json.loads((COMMON / 'COMMON-SUBJECT.proposto.json').read_bytes())
    common_subject['f06SubjectSha256'] = sha(f06_subject.read_bytes())
    common_raw = canonical(common_subject)
    manifest_raw = (COMMON / 'MANIFEST-R4.proposto.json').read_bytes()
    assert common_subject['manifestSha256'] == sha(manifest_raw)
    assert common_subject['fileSha256']['coordinator.py'] == PIN
    with tempfile.TemporaryDirectory(prefix='mars-generation-') as name:
        replica = Path(name)
        (replica / 'COMMON-SUBJECT.json').write_bytes(common_raw)
        (replica / 'MANIFEST-R4.json').write_bytes(manifest_raw)
        for leaf in ('coordinator.py', 'original-parent-adapter.cjs'):
            data = (COMMON / 'pacchetto' / leaf).read_bytes()
            assert sha(data) == common_subject['fileSha256'][leaf]
            (replica / leaf).write_bytes(data)
        current = json.loads((COMMON / 'CURRENT.proposto.json').read_bytes())
        current.update(state='COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS', reviews={})
        previous_hash = None
        for role in ('ARB', 'RQ'):
            leaf = f'COMMON-{role}.json'
            body = {'role': role, 'decision': 'APPROVED', 'subjectSha256': sha(common_raw),
                    'manifestSha256': sha(manifest_raw)}
            if previous_hash is not None:
                body['arbSha256'] = previous_hash
            data = canonical({'body': body})
            (replica / leaf).write_bytes(data)
            previous_hash = sha(data)
            current['reviews'][leaf] = {'sha256': previous_hash, 'path': str(root / leaf), 'result': 'APPROVED'}
        state_ids = [['101', f'{index:032x}'] for index in range(1, 5)]
        previous_lock, next_lock = ['101', '1' * 32], ['101', '2' * 32]
        current['archiveObserver'] = {'stateIds': state_ids, 'lockId': next_lock}
        selector = replica / 'GENERATION.json'
        marker = canonical({'old': previous_lock, 'new': next_lock})
        selector.write_bytes(marker)
        current_raw = canonical(current)
        (replica / 'CURRENT.json').write_bytes(current_raw)
        policy = dict(protocol='DSG_R4_GENERATION_IDENTITY_V1', previousChain=state_ids,
                      previousLock=previous_lock, selectorId=['101', '3' * 32], selectorSha256=sha(marker),
                      next=dict(protocol='DSG_R4_REGISTRY_IDENTITY_V1', statePath=str(state), stateChain=state_ids,
                                currentSha256=sha(current_raw), lock=next_lock))

        def attempt(machine, descriptor=current):
            raw_current = canonical(descriptor)
            (replica / 'CURRENT.json').write_bytes(raw_current)
            command = [python, '-I', '-S', '-B', str(root / 'coordinator.py'), '--milestone', 'BKL-046',
                       '--operation', source['OPERATION'], '--guardian', '--identity-v2',
                       '--registry-current-sha256', sha(raw_current)]
            policy_raw = canonical(machine)
            proposal = {'schema': source['SCHEMA'], 'host': 'DSG-SHARED', 'operation': source['OPERATION'],
                        'qualification': 'READ_ONLY_ORIENTATION', 'authorizesAdmission': False,
                        'runtime': {'path': python, 'sha256': python_sha}, 'currentSha256': sha(raw_current),
                        'manifestSha256': sha(manifest_raw), 'coordinatorSha256': PIN,
                        'commonSubjectSha256': sha(common_raw), 'f06SubjectSha256': sha(f06_subject.read_bytes()),
                        'machinePolicySha256': sha(policy_raw), 'argvSha256': sha(canonical(command))}
            raw = canonical(proposal)
            assert run(python, raw, sha(raw), replica, read_policy=lambda: policy_raw) == command

        attempt(policy)
        expect(lambda: attempt(policy['next']), 'GENERATION_POLICY_REQUIRED')
        expect(lambda: attempt(policy, dict(current, sharedState=str(root / 'state'))), 'CURRENT_SCOPE')
        expect(lambda: attempt(dict(policy, next=dict(policy['next'], currentSha256='a' * 64))), 'MACHINE_POLICY_SCOPE')
        selector.write_bytes(marker + b' ')
        expect(lambda: attempt(policy), 'SELECTOR_PIN')
        selector.write_bytes(marker)
        expect(lambda: attempt(dict(policy, previousLock=next_lock)), 'SELECTOR_SCOPE')
        attempt(policy)
    (HERE / 'finali/COMMON-SUBJECT.riallineato.json').write_bytes(common_raw)
    print(json.dumps({'orientationCommandVerified': True, 'refusals': 5, 'f06SubjectSha256': sha(f06_subject.read_bytes()),
                      'commonSubjectSha256': sha(common_raw), 'fixtureReviewRecords': True,
                      'serviceStarted': False, 'admissionRequested': False, 'pixInsightStarted': False}, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
