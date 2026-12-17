"""Write deliberately synthetic orientation evidence in a disposable R4 fixture."""

from hashlib import sha256
import json
from pathlib import Path
import sys


def sha(raw):
    return sha256(raw).hexdigest()


def main(stage, scenario):
    sys.path.insert(0, str(stage / 'probe'))
    from chiudi_sonda import EXIT, FRAME, INTENT, PENDING, PERMIT
    from conferma import wire
    from dispatch_padre import dispatch_frame
    from permessi_sonda import release_request
    from ricevuta_orientamento import RESULT

    handoff = json.loads(sys.stdin.readline())
    forwarded = json.loads(sys.stdin.readline())
    admitted = handoff['admission']
    request = forwarded['request']
    assert forwarded == dispatch_frame(handoff, {key: forwarded[key]
        for key in ('subjectSha256', 'request', 'nonce', 'liveToken')})
    assert handoff['schema'] == 'ZTF_R4_PARENT_HANDOFF_V1'
    root = Path(handoff['workRoot']).resolve(strict=True)
    assert root.drive == 'O:' and root.parent.name.startswith('DSG-R4-release-fixture-') and root.name == admitted['reservation']

    def write(leaf, raw):
        with (root / leaf).open('xb') as stream:
            stream.write(raw)
        return sha(raw)

    # These bytes model evidence files, not a real application window or a signed authorization.
    window = {'pid': admitted['originalParentPid'] + 1, 'session': admitted['session'],
              'hwnd': '4242', 'creationFiletime': '424242'}
    observation = {'admission': admitted, 'pid': window['pid'], 'creationFiletime': window['creationFiletime'],
                   'scriptSha256': '3'*64, 'rawObservations': {'scope': {'request': request}}}
    observation_pin = write(RESULT, wire(observation))
    screen = b'fixture screenshot bytes, no GUI capture'
    screen_pin = write(FRAME, screen)
    close_request = dict(window, action='CLOSE_ORIENTATION_PROBE', operation=admitted['operation'],
                         reservation=admitted['reservation'], request=request, observationSha256=observation_pin,
                         screenshotSha256=screen_pin, windowSha256=sha(wire(window)),
                         scriptSha256=observation['scriptSha256'], claimSha256=handoff['claimSha256'])
    intent = {'schema': 'BKL046_ZTF_ORIENTATION_CLOSE_INTENT_V1', 'request': close_request, 'window': window}
    write(INTENT, wire(intent))
    write(PENDING, wire(dict(intent, schema='BKL046_ZTF_ORIENTATION_CLOSE_OBSERVATION_V1')))
    proof = dict(close_request, exitCode=0, windowGone=True, originalHandleVerified=True)
    permit = {'body': {'schema': 'ZTF_ORIENTATION_ACTION_PERMIT_V1', 'request': release_request(proof)},
              'signature': 'fixture-only-not-a-signature'}
    permit_pin = write(PERMIT, wire(permit))
    decision = {'action': 'RELEASE_ORIENTATION_PROBE', 'reservation': admitted['reservation'],
                'claimSha256': handoff['claimSha256'], 'observationSha256': observation_pin}
    pin = write(EXIT, wire({'schema': 'BKL046_ZTF_ORIENTATION_SIGNED_EXIT_RELEASE_V1', 'admission': admitted,
                           'proof': proof, 'decision': decision, 'operatorPermitSha256': permit_pin}))
    if scenario == 'changed_frame':
        (root / FRAME).write_bytes(screen+b' altered')
    print(json.dumps({'evidenceSha256': pin, 'originalExitVerified': True}), flush=True)
    return 23 if scenario == 'nonzero_exit' else 0


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2]))
