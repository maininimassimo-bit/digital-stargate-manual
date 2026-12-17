"""Exercise the actual candidate Lease and registry decoder after the replica cutover."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

PREVIOUS = Path(__file__).resolve().parent.parent / 'BKL046-051-R4-Passaggio-Due-Generazioni-20261209/verifica.py'
PREVIOUS_SHA = '3f77f22f2b1b2b82c5ed01fcdf674d021cbad87ab4daacf44c3de084c17b7ceb'


def pin(identity):
    return [str(identity[0]), identity[1].hex()]


def scenario(prior, readonly, types, phase, fault=None):
    api = types['WindowsFiles']()
    binding = types['pinned_registry_module']('registry_binding.py')
    identita = types['pinned_registry_module']('identita.py')
    with tempfile.TemporaryDirectory(prefix='fixture-', dir=prior['ROOT']) as folder:
        root = Path(folder)
        old, new, selector = prior['paths'](root)
        for path in (old, new):
            path.parent.mkdir(parents=True)
            path.touch(exist_ok=False)
        (old.parent.parent / 'coordinator.py').write_bytes(prior['OLD'].read_bytes())
        current_file = new.parent.parent / 'CURRENT.json'
        chain, expected_lock = binding['identity_fields'](api, new.parent, types)
        record = {'protocol': 'DSG_R4_ARCHIVE_OBSERVER_V1', 'stateIds': list(map(pin, chain)),
                  'lockId': pin(expected_lock), 'archiveId': pin(chain[-1])}
        current = json.dumps({'archiveObserver': record}).encode()
        current_file.write_bytes(current)
        digest = sha256(current).hexdigest()
        policy = json.dumps({
            'protocol': binding['SCHEMA'], 'statePath': str(new.parent),
            'stateChain': list(map(pin, chain)), 'lock': pin(expected_lock), 'currentSha256': digest,
        })
        anchored = binding['scope_from_binding'](policy, new.parent, digest, types, identita['bound_state'])
        try:
            prior['stamp'](api, types, new, readonly, True)
            stopped = subprocess.run(
                [sys.executable, '-I', '-S', '-B', str(PREVIOUS), str(root), phase],
                capture_output=True, timeout=15, check=False,
            )
            if stopped.returncode != 73 or stopped.stdout or stopped.stderr:
                raise RuntimeError(f'Cutover process did not stop as expected: {stopped.stderr!r}')
            legacy = prior['historical_probe'](old)
            if fault == 'selector':
                altered = json.loads(selector.read_bytes())
                altered['new'] = altered['old']
                selector.write_text(json.dumps(altered), encoding='utf-8')
            if fault == 'current':
                current_file.write_bytes(current + b' ')
            if fault == 'active':
                (new.parent / 'active.json').write_bytes(b'{"reservation":"retained-fixture"}')
            calls = []

            @contextmanager
            def scope(state):
                if not selector.is_file():
                    raise ValueError('SELECTOR_ABSENT')
                with api.reader(selector) as (selector_handle, stream):
                    _, raw = api.snapshot(selector_handle, stream)
                    predecessor = api.open(old, 0x80000080, 1, 0)
                    try:
                        observed = {'old': prior['lock_identity'](api, predecessor), 'new': pin(expected_lock)}
                        if (json.loads(raw) != observed or observed['old'] == observed['new'] or
                                not api.info(predecessor, 0, types['BasicInfo']).attributes & 1):
                            raise ValueError('SELECTOR_MISMATCH')
                        with anchored(state) as verify:
                            yield verify
                    finally:
                        api.close_handle(predecessor)

            def scan():
                calls.append(True)
                return []

            lease = types['Lease']('BKL-051', prior['OP'], new.parent, scan, checked_release=True)
            try:
                lease.acquire(registry_scope=scope)
            except (OSError, ValueError, RuntimeError) as error:
                if calls or list(new.parent.glob('*-acquired.json')):
                    raise ValueError('Rejected attempt reached the scanner or created a receipt') from error
                active = new.parent / 'active.json'
                if fault == 'active':
                    if active.read_bytes() != b'{"reservation":"retained-fixture"}':
                        raise ValueError('Held reservation was changed') from error
                elif active.exists():
                    raise ValueError('Rejected attempt wrote active.json') from error
                result = error.winerror if isinstance(error, OSError) else str(error)
                return [legacy, result]
            try:
                reservation = lease.record['reservation']
                acquired = new.parent / f'{reservation}-acquired.json'
                before = acquired.read_bytes()
                if json.loads(before) != json.loads((new.parent / 'active.json').read_bytes()):
                    raise ValueError('Acquired record differs from active record')
                now = wintypes.FILETIME()
                ctypes.WinDLL('kernel32').GetSystemTimeAsFileTime(ctypes.byref(now))
                earliest = (now.dwHighDateTime << 32) | now.dwLowDateTime
                witness_code = 37 if fault == 'parentFailure' else 0
                child = subprocess.Popen(
                    [sys.executable, '-I', '-S', '-B', '-c',
                     f'import sys; sys.stdin.read(); raise SystemExit({witness_code})'],
                    stdin=subprocess.PIPE, close_fds=True,
                )
                original = None
                try:
                    original = types['OriginalProcess'](child.pid, os.getpid(), earliest)
                    lease.write_record(f'{reservation}-original.json', original.identity)
                    child.communicate(input=b'', timeout=15)
                    code = original.exit_code()
                    if code != witness_code:
                        raise ValueError('Witness exit code differs')
                    try:
                        lease.release_after_exit(code)
                    except RuntimeError as error:
                        if fault != 'parentFailure' or str(error) != 'PARENT_FAILED_RESERVATION_RETAINED':
                            raise
                        if ((new.parent / 'active.json').read_bytes() != before or
                                (new.parent / f'{reservation}-released.json').exists()):
                            raise ValueError('Failed witness did not keep its reservation') from error
                        return [legacy, str(error)]
                    if fault == 'parentFailure':
                        raise ValueError('Failed witness released the fixture reservation')
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=15)
                    if child.stdin is not None:
                        child.stdin.close()
                    if original is not None:
                        original.close()
                receipt = json.loads((new.parent / f'{reservation}-released.json').read_bytes())
                if (receipt['reservation'] != reservation or receipt['parentExitCode'] != 0 or
                        (new.parent / 'active.json').exists() or acquired.read_bytes() != before or len(calls) != 2):
                    raise ValueError('Release receipt or reservation custody differs')
                return [legacy, 'RESERVED_RELEASED']
            finally:
                lease.close_handle()
        finally:
            prior['stamp'](api, types, old, readonly, False)
            prior['stamp'](api, types, new, readonly, False)


def main():
    if sha256(PREVIOUS.read_bytes()).hexdigest() != PREVIOUS_SHA:
        raise ValueError('Cutover harness pin')
    prior = runpy.run_path(str(PREVIOUS))
    readonly, types = prior['load_tools']()
    cases = [
        ('beforeSeal', None, [0, 'SELECTOR_ABSENT']),
        ('afterSeal', None, [5, 'SELECTOR_ABSENT']),
        ('afterPublish', None, [5, 5]),
        ('afterEnable', None, [5, 'RESERVED_RELEASED']),
        ('afterEnable', 'selector', [5, 'SELECTOR_MISMATCH']),
        ('afterEnable', 'current', [5, 'R4_REGISTRY_CURRENT_CHANGED']),
        ('afterEnable', 'active', [5, 'UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY']),
        ('afterEnable', 'parentFailure', [5, 'PARENT_FAILED_RESERVATION_RETAINED']),
    ]
    results = {}
    for phase, fault, expected in cases:
        observed = scenario(prior, readonly, types, phase, fault)
        if observed != expected:
            raise ValueError(f'{phase}/{fault}: expected {expected}, got {observed}')
        results[fault or phase] = {'legacyLease': observed[0], 'candidateLease': observed[1]}
    print(json.dumps({'scenarios': results, 'fixtureOnly': True, 'canonicalRegistryAccessed': False,
                      'machineRegistryWritten': False, 'nativeAdmission': False, 'pixInsightStarted': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
