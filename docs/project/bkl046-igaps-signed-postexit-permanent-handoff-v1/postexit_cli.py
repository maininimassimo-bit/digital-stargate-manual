"""Bound verifier transport for a receipt authenticated by the supervisor."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import sys

POST_PIN="e549570629cd7f6de21677f3af960da7957d415f7d6305a01994f36294989f9a"
CMP_PIN="d1aed544db6f49b767705d62718c4417eb3118b5a94b7c2845a1f7f363ebb61d"


def module(path,pin):
    source=path.read_bytes()
    if sha256(source).hexdigest()!=pin:
        raise ValueError("IGAPS_HANDOFF_MODULE_PIN")
    scope={"__name__":"igaps_pinned_verifier"}
    exec(compile(source,str(path),"exec"),scope)
    return scope


def raw(path,limit):
    with path.open("rb") as stream:
        data=stream.read(limit+1)
    if not 0<len(data)<=limit:
        raise ValueError("IGAPS_HANDOFF_ARCHIVE_LIMIT")
    return data


def main():
    deps,post,compare,kit,archive=map(Path,sys.argv[1:])
    incoming=sys.stdin.buffer.read(32769)
    if not 0<len(incoming)<=32768:
        raise ValueError("IGAPS_HANDOFF_PACKET_SIZE")
    packet=json.loads(incoming)
    if set(packet)!={"contextBase64","contextSha256","envelopeBase64","envelopeSha256","failurePresent"}:
        raise ValueError("IGAPS_HANDOFF_PACKET_FIELDS")
    context=base64.b64decode(packet["contextBase64"],validate=True)
    envelope=base64.b64decode(packet["envelopeBase64"],validate=True)
    verifier=module(post,POST_PIN)
    sys.argv=[str(compare),str(deps)]
    scorer=module(compare,CMP_PIN)
    report=verifier["verify"](context,packet["contextSha256"],envelope,packet["envelopeSha256"],
        raw(archive,48*1024*1024),kit,scorer["compare"],failure_present=packet["failurePresent"])
    print(json.dumps(report,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
