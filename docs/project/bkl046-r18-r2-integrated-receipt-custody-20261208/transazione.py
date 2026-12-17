"""Exercise a separate issuer and an NTFS journal over bounded replica IPC."""
from base64 import b64decode,b64encode
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
from custodia import commit_receipt,digest,require

NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SUBJECT="accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478"


def read_frame():
    raw=sys.stdin.buffer.readline(65537)
    require(0<len(raw)<=65536 and raw.endswith(b"\n"),"R18_TRANSACTION_FRAME")
    value=json.loads(raw)
    require(type(value) is dict,"R18_TRANSACTION_FRAME")
    return value


def send_frame(value):
    print(json.dumps(value,separators=(",",":"),sort_keys=True),flush=True)


def decode(value):
    actual=b64decode(value,validate=True)
    require(b64encode(actual).decode()==value,"R18_TRANSACTION_BASE64")
    return actual


def main(root):
    require(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED" and
            root.resolve(strict=True)==root and root.drive=="O:" and
            root.parent.name.startswith("r18-integrated-journal-"),"R18_REPLICA_ROOT")
    require(digest(NODE.read_bytes())==NODE_PIN,"R18_NODE_PIN")
    message=read_frame()
    require(set(message)=={"schema","role","subject","policy","policySha256","body","arbReceipt",
                           "ownerRevision","stop"} and message["schema"]=="R18_JOURNAL_REPLICA_FRAME_V1" and
            message["subject"]==SUBJECT and message["role"] in ("ARB","RQ") and
            message["stop"] in ("none","staged","published"),"R18_TRANSACTION_CONFIG")
    policy=decode(message["policy"])
    body_raw=decode(message["body"])
    require(digest(policy)==message["policySha256"],"R18_TRANSACTION_POLICY")
    seq=0

    def request(action):
        nonlocal seq
        seq+=1
        send_frame(dict(command=action,sequence=seq))
        answer=read_frame()
        require(answer.get("sequence")==seq,"R18_TRANSACTION_SEQUENCE")
        return answer

    def owner_check():
        answer=request("owner")
        require(set(answer)=={"sequence","revision"} and answer["revision"]==message["ownerRevision"],
                "R18_TRANSACTION_OWNER_CHANGED")

    def issue():
        owner_check()
        answer=request("issue")
        require(set(answer)=={"sequence","receipt"},"R18_TRANSACTION_SIGNER_RESPONSE")
        return decode(answer["receipt"])

    def verify(raw,expected):
        owner_check()
        args=dict(role=message["role"],policy=message["policy"],policySha256=message["policySha256"],
                  expected=b64encode(expected).decode(),receipt=b64encode(raw).decode(),arbReceipt=message["arbReceipt"])
        work=subprocess.run([str(NODE),str(ROOT/"verifica-ricevuta.cjs"),"verify"],
                            input=json.dumps(args).encode(),capture_output=True,timeout=8,
                            creationflags=subprocess.CREATE_NO_WINDOW)
        return work.returncode==0 and work.stdout==b"PASS" and not work.stderr

    def checkpoint(stage):
        if message["stop"]==stage:
            os._exit(37)

    try:
        # Fail before consuming the intent if the Owner decision has already changed.
        owner_check()
        outcome,receipt=commit_receipt(root,role=message["role"],policy_sha256=message["policySha256"],
            subject_sha256=SUBJECT,body_raw=body_raw,issue=issue,verify=verify,checkpoint=checkpoint)
        send_frame(dict(status=outcome,receipt=b64encode(receipt).decode()))
    except ValueError as exc:
        send_frame(dict(status="REFUSED",reason=str(exc)))


if __name__=="__main__":
    main(Path(sys.argv[1]))