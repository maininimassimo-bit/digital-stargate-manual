"""Run the frozen MARS close procedure against a real test window only."""

from hashlib import sha256
from base64 import b64decode
import json
from pathlib import Path
import subprocess
import sys


TITLE = 'BKL046 v612 - Finestra testimone'
WITNESS_PIN = '08cd002a96a5612db6bf788743899b7866173ab066a95502d888d4c89e9ef01b'


def sha(raw):
    return sha256(raw).hexdigest()


def make_observations(verifier, scope, pid):
    fields = {}
    for field in verifier.FIELDS:
        ref = verifier.frames()[field]['reference']
        fields[field] = {'width': ref['width'], 'height': ref['height'],
                         'input': {key: ref['input'][key] for key in ('sha256', 'byteLength')}, 'modes': {}}
        for mode in verifier.MODES:
            rows = []
            for x, y, value, ra, dec in ref['sentinels']:
                x, y = verifier.pixels(x, y, ref['width'], ref['height'], mode)
                rows.append({'x': x, 'y': y, 'sample': value if mode == 'direct' else value+1,
                             'world': [[ra, dec], [(ra+.01) % 360, dec]]})
            fields[field]['modes'][mode] = rows
    return {'schema': 'BKL046_ZTF_ORIENTATION_OBSERVATIONS_V1', 'scope': scope, 'pid': pid, 'fields': fields}


def main(stage, state, exe, node, scenario):
    assert sha(exe.read_bytes()) == WITNESS_PIN
    assert state.drive == 'C:' and state.name == 'state' and state.parent.parent.name == 'fixture-ntfs'
    sys.path.insert(0, str(stage / 'probe'))
    import verifica
    from applicazione import observe_spawn
    from chiudi_sonda import FRAME, close_orientation, durable
    from assembla import assemble
    from conferma import PIPE_PREFIX, wire
    from dispatch_padre import dispatch_frame
    from fonte_r4 import ProcessWitness, ReadAuthority, kernel
    from permessi_sonda import release_request
    from ricevuta_orientamento import RESULT

    handoff = json.loads(sys.stdin.readline())
    forwarded = json.loads(sys.stdin.readline())
    admitted = handoff['admission']
    assert forwarded == dispatch_frame(handoff, {key: forwarded[key]
        for key in ('subjectSha256', 'request', 'nonce', 'liveToken')})
    root = Path(handoff['workRoot']).resolve(strict=True)
    assert root.drive == 'O:' and root.parent.name.startswith('DSG-MARS-UI-fixture-') and root.name == admitted['reservation']
    original = json.loads((state / f"{admitted['reservation']}-original.json").read_bytes())
    original_witness = ProcessWitness(original['pid'], original['creationFiletime'], admitted['session'])
    guard_witness = ProcessWitness(handoff['guardianPid'], int(handoff['guardianCreationFiletime']), handoff['guardianSession'])
    marker = root / 'fixture-window.txt'
    durable(marker, b'Finestra di collaudo MARS R4. Nessuna elaborazione PixInsight.')
    child = None
    app_witness = None
    signer = None
    try:
        authority = ReadAuthority(state, directory_id=handoff['registryDirectoryIdentity'], reservation=admitted['reservation'],
            original=original_witness, guardian=guard_witness, caller_pid=handoff['callerPid'],
            record_pins=handoff['recordPins'], operation=admitted['operation'])
        assert authority.read() == admitted
        signer = subprocess.Popen([str(node), str(Path(__file__).with_name('permessi-fixture.cjs')), str(stage)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)

        def signed(action, argument):
            assert authority.read() == admitted
            signer.stdin.write(json.dumps({'name': action, 'argument': argument})+'\n')
            signer.stdin.flush()
            reply = json.loads(signer.stdout.readline())
            if not reply['ok']:
                raise ValueError(reply['error'])
            return reply['result']

        assert signed('configure', dict(admission=admitted, claimSha256=handoff['claimSha256'],
            sessionNonce=handoff['sessionNonce'], corruptRelease=scenario=='corrupted'))
        scope = {key: admitted[key] for key in ('operation', 'reservation', 'session')}
        scope.update(request=forwarded['request'], subjectSha256=forwarded['subjectSha256'])
        nonce = forwarded['nonce']
        live = {'endpoint': PIPE_PREFIX+sha(('BKL046-ZTF-LIVE-R4:'+nonce).encode('ascii'))[:32],
                'tokenSha256': sha(forwarded['liveToken'].encode('ascii'))}
        profile = {'reservation': admitted['reservation'], 'slot': 2, 'configDirectory': 'C:/Fixture/MARS'}
        script, script_pin = assemble(scope=scope, nonce=nonce, live_pin=live, native_profile=profile)
        assert script_pin == sha(script) and b'new CryptographicHash(256)' in script
        durable(root / 'fixture-assembled.js', script)
        assert signed('start', dict(admitted, action='START_ORIENTATION_PROBE', claimSha256=handoff['claimSha256'],
                                   scriptSha256=script_pin, argvSha256=sha(wire([str(exe), str(marker)])), profileSlot=2))
        child = subprocess.Popen([str(exe), str(marker)], creationflags=subprocess.CREATE_NO_WINDOW)
        app_witness = observe_spawn(child)

        class Application:
            process = child

            def observe(self):
                app_witness.check()
                return {'pid': app_witness.pid, 'session': app_witness.session,
                        'creationFiletime': str(app_witness.creation)}

            def verify_exit(self):
                assert child.poll() is not None and kernel.WaitForSingleObject(app_witness.handle, 0) == 0
                return {'pid': app_witness.pid, 'session': app_witness.session,
                        'creationFiletime': app_witness.creation, 'exitCode': child.returncode}

        observations = make_observations(verifica, scope, child.pid)
        selected = verifica.verify_observations(observations, expected_scope=scope, expected_pid=child.pid, max_arcsec=.05)
        receipt = {'schema': 'BKL046_ZTF_ORIENTATION_OBSERVATION_RECEIPT_V1', 'admission': admitted,
                   'pid': child.pid, 'creationFiletime': str(app_witness.creation), 'scriptSha256': script_pin,
                   'rawObservations': observations, 'selected': selected}
        if scenario == 'altered-script':
            receipt['scriptSha256'] = sha(script+b'\n')
        durable(root / RESULT, wire(receipt))
        permits = []

        def authorize_release(proof):
            request = release_request(proof)
            reply = signed('release', {'request': request, 'proof': proof})
            permits.append(b64decode(reply['packet'], validate=True))
            return reply['decision']

        result = close_orientation(work=root, admitted=admitted,
            claim={'action': 'ACQUIRE', 'claimSha256': handoff['claimSha256']}, application=Application(),
            read_live=authority.read, script_sha256=script_pin, max_arcsec=.05, title=TITLE, window_class=None,
            authorize_close=lambda request: signed('close', request),
            consume_close=lambda permit, request: signed('consumeClose', {'ticket': permit, 'request': request}),
            authorize_release=authorize_release, seconds=10, read_release_permit=lambda: permits[0])
        assert len(permits) == 1 and (root / FRAME).read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
        print(json.dumps(result), flush=True)
    except ValueError as error:
        expected = {'corrupted': 'MARS_AUTH_SIGNATURE', 'altered-script': 'ZTF_ORIENTATION_CLOSE_OBSERVATION'}
        if str(error) != expected.get(scenario):
            raise
        durable(root / 'fixture-signature-refused.txt', str(error).encode('ascii'))
        return 19
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            child.wait(timeout=10)
        if app_witness is not None:
            app_witness.close()
        if signer is not None:
            signer.stdin.close()
            try:
                signer.wait(timeout=10)
            except subprocess.TimeoutExpired:
                signer.kill()
                signer.wait(timeout=10)
            finally:
                signer.stdout.close()
                signer.stderr.close()
        original_witness.close()
        guard_witness.close()


if __name__ == '__main__':
    raise SystemExit(main(*map(Path, sys.argv[1:5]), sys.argv[5]))
