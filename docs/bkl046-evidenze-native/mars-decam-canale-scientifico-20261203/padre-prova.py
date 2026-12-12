import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from autorita_padre import ParentAuthority

scope,profile,start,close,mode=json.loads(sys.stdin.buffer.readline())
channel=ParentAuthority(sys.stdin.buffer,sys.stdout.buffer,scope)
proof={key:close[key] for key in ("reservation","terminalSha256","frameSha256","pid","creationFiletime")}
proof.update(exitCode=0,windowGone=True,originalHandleVerified=True)
errors=dict(replay="DECAM_CHANNEL_ORDER_OR_SCOPE",reply="DECAM_CHANNEL_RESPONSE_SCOPE",
            drift="DECAM_CHANNEL_PARENT_DRIFT",timeout="DECAM_CHANNEL_SIGNER_DEADLINE",
            early="DECAM_CHANNEL_ORDER_OR_SCOPE",terminal="MARS_AUTH_CLOSE_TERMINAL")
try:
    assert channel.verify_reviewed_trial(close["descriptorSha256"],profile) is True
    permit=channel.issue_start(scope,dict(startupSha256=start["entrySha256"],bindingSha256=start["bindingSha256"]))
    assert channel.consume_start(permit,start) is True
    if mode=="replay":
        channel.consume_start(permit,start)
    assert channel.assert_running() is True
    close_permit=channel.issue_close(close)
    if mode=="early":
        channel.finish(proof)
    assert channel.consume_close(close_permit,close) is True
    assert channel.finish(proof) is True
except ValueError as exc:
    assert str(exc)==errors.get(mode),exc
    raise SystemExit(13)
assert mode=="valid"
