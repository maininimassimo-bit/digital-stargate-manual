import json
from pathlib import Path
import sys
import tempfile
from threading import RLock

sys.path.insert(0,str(Path(__file__).parent))
from custodia import PreparedHandoff
from custodia_profilo import ProfileCustody


def test():
    with tempfile.TemporaryDirectory(prefix="lab-profile-",dir=Path(__file__).parent) as name:
        profile = Path(name)
        (profile/"core-001-pxi.settings").write_bytes(b"fixture")
        scope = {"reservation":"1374a36a-4a56-45a1-9e03-29d6551bb0a0","session":2}
        guard = ProfileCustody(profile,scope,221)
        handoff = PreparedHandoff.__new__(PreparedHandoff)
        handoff._lifecycle = RLock()
        handoff._state = "READY"
        handoff.directory = profile
        handoff.verify_before_launch = lambda: {"startupScriptSha256":"a"*64}
        attempts = 0

        def permit(pins):
            assert pins["startupScriptSha256"] == "a"*64
            (profile/"filters-221-pxi.xspd").write_bytes(b"introduced after permit")
            return True

        def launch(_):
            nonlocal attempts
            attempts += 1
            raise AssertionError("Unexpected launch")

        try:
            handoff.create_original(permit,launch,preflight=guard.assert_before_launch)
        except ValueError as exc:
            assert str(exc) == "ZTF_PROFILE_SLOT_OCCUPIED"
        else:
            raise AssertionError("Post-permit collision accepted")
        assert handoff._state == "READY" and attempts == 0
        return dict(collisionAfterPermitRejected=True,remainedReady=True,spawnAttempts=attempts)


print(json.dumps(test()))
