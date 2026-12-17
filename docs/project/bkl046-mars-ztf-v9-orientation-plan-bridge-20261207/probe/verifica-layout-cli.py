"""Run the pinned orientation handoff verifier as an isolated child."""
from base64 import b64decode,b64encode
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from conferma import require,wire
from fonte_r4 import from_pairs
from orientamento_al_piano import derive_native_layout

raw=sys.stdin.buffer.read(8193)
require(0<len(raw)<=8192,"ZTF_HANDOFF_CLI_SIZE")
request=json.loads(raw,object_pairs_hook=from_pairs)
require(wire(request)==raw and set(request)=={"work","policyRaw","policySha256"},"ZTF_HANDOFF_CLI_FRAME")
layout,evidence=derive_native_layout(work=request["work"],policy_raw=b64decode(request["policyRaw"],validate=True),
                                     policy_sha256=request["policySha256"])
sys.stdout.buffer.write(wire(dict(layout=b64encode(layout).decode("ascii"),evidence=evidence)))
