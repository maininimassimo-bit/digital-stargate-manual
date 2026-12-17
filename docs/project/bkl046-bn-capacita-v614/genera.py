"""Render the pinned PJSR capture entry without starting an application."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from uuid import UUID

MATRIX_PIN = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"
BODY_PIN = "24f115479aed2812437d5148824090f680d482b6a95a98b62fd4defe5f034ee2"
FIELDS = {"schema","milestone","operation","reservation","requestSha256","activeSha256",
          "originalSha256","pid","callerPid","creationFiletime","nonce"}

def once(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("DUPLICATE_BINDING_FIELD")
    return result

def render(template, body, binding):
    b = json.loads(binding,object_pairs_hook=once)
    if (set(b) != FIELDS or b["schema"]!="BKL046-BN-PJSR-binding-v1" or b["milestone"]!="BKL-046"
        or not re.fullmatch(r"[a-f0-9]{32}",b["operation"])
        or str(UUID(b["reservation"]))!=b["reservation"]
        or any(not re.fullmatch(r"[a-f0-9]{64}",b[name])
               for name in ("requestSha256","activeSha256","originalSha256","nonce"))
        or any(type(b[name]) is not int or b[name]<=0 for name in ("pid","callerPid"))
        or not re.fullmatch(r"[1-9][0-9]{16,18}",b["creationFiletime"])
        or sha256(body).hexdigest()!=BODY_PIN):
        raise ValueError("CAPTURE_BINDING_OR_SOURCE_INVALID")
    root = "//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046/BKL046-BN-native/" + b["operation"]+"-"+b["reservation"]
    scope = {name:b[name] for name in ("operation","reservation","requestSha256","nonce")}
    scope.update(bindingSha256=sha256(binding).hexdigest(),matrixSha256=MATRIX_PIN)
    entry = template.decode("utf-8").replace("\r\n","\n")
    for needle,value in (("@ROOT@",root),("@SCOPE@",scope)):
        if entry.count(needle) != 1:
            raise ValueError("CAPTURE_TEMPLATE_MARKER_INVALID")
        entry = entry.replace(needle,json.dumps(value,separators=(",",":")))
    script="#engine v8-private\n"+body.decode("utf-8").replace("\r\n","\n")+"\n"+entry
    return script.replace("\n","\r\n").encode("utf-8")

if __name__ == "__main__":
    template, body, binding, target = (Path(arg) for arg in sys.argv[1:])
    with target.open("xb") as f:
        f.write(render(template.read_bytes(),body.read_bytes(),binding.read_bytes()))
