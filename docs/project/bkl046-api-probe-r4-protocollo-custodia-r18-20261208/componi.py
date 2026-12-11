from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).parent
RELEASE_SHA = "5067971e0a9852ad5568f31cd16cdd1d1c0fa248a67e03dcd628c0cb205fc124"
ADAPTER_SHA = "2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2"
CUSTODY_SHA = "2df6b003dbb269a4f37ea062892c2e210447f23f7f35aef37a7613c9760583c4"


def exact(path, digest):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path}")
    return raw.decode("utf-8").replace("\r\n", "\n")


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"SOURCE_LAYOUT: {old}")
    return source.replace(old,new)


def guardian(release):
    transfer = exact(ROOT / "launch_custody.py", CUSTODY_SHA)
    transfer = replace(transfer, "from release_custody import WindowsFiles",
                       "# WindowsFiles is defined in this same verified source.")
    source = exact(release, RELEASE_SHA)
    source = replace(source, "\ndef serve(milestone,", "\n" + transfer + "\n\ndef serve(milestone,")
    source = replace(source,
        "def serve(milestone, operation, state=STATE, scanner=scan_pixinsight):",
        "def serve(milestone, operation, state=STATE, scanner=scan_pixinsight, *, share_launch_custody=False):")
    source = replace(source, "return serve_bound(milestone, operation, state, scanner, live_pid)",
        "return serve_bound(milestone, operation, state, scanner, live_pid, share_launch_custody=share_launch_custody)")
    source = replace(source, "def serve_bound(milestone, operation, state, scanner, live_pid):",
        """def serve_bound(milestone, operation, state, scanner, live_pid, *, share_launch_custody=False):
    if share_launch_custody and (milestone != 'BKL-051' or re.fullmatch('[a-f0-9]{32}', operation) is None):
        raise ValueError('R4_LAUNCH_CUSTODY_OPERATION')""")
    source = replace(source, "        print(json.dumps(dict(status='LEASE_READY', reservation=lease.record['reservation'])), flush=True)",
        """        ready = dict(status='LEASE_READY', reservation=lease.record['reservation'])
        if share_launch_custody:
            handles = LaunchHandles()
            ready.update(guardian=list(handles.process_identity(handles.current())),
                         lock=list(handles.lock_identity(lease.handle)))
        print(json.dumps(ready), flush=True)""")
    source = replace(source,
        "        print(json.dumps(dict(original.identity,status='ORIGINAL_BOUND',creationFiletime=str(original.identity['creationFiletime']))), flush=True)",
        """        bound = dict(original.identity, status='ORIGINAL_BOUND', creationFiletime=str(original.identity['creationFiletime']))
        if share_launch_custody:
            bound['launchCustody'] = transfer_launch_custody(lease, original.identity)
        print(json.dumps(bound), flush=True)""")
    source = replace(source, "    parser.add_argument('--identity-v2', action='store_true')",
                     "    parser.add_argument('--identity-v2', action='store_true')\n    parser.add_argument('--launch-custody-v1', action='store_true')")
    source = replace(source, "        return serve(args.milestone, args.operation)",
        "        return serve(args.milestone, args.operation, share_launch_custody=args.launch_custody_v1)")
    compile(source, "guardian-with-handoff.py", "exec")
    return source


def adapter(path):
    source = exact(path, ADAPTER_SHA)
    source = replace(source, "const path=require('node:path');",
                     "const path=require('node:path');\nconst {checkPin,deliver}=require('./handoff.cjs');")
    source = replace(source, "async function startOriginal({identityProtocol,python,milestone,operation,start}) {",
                     "async function startOriginal({identityProtocol,python,milestone,operation,start,lockPin}) {")
    source = replace(source, " if(identityProtocol!=='DSG_PARENT_IDENTITY_FD3_V2')throw Error('IDENTITY_PROTOCOL_REQUIRED_BEFORE_LEASE');",
        """ if(identityProtocol!=='DSG_PARENT_IDENTITY_FD3_V2' || milestone!=='BKL-051' ||
    typeof operation!=='string' || !/^[a-f0-9]{32}$/.test(operation))throw Error('LAUNCH_CUSTODY_OPERATION_REQUIRED');
 checkPin(lockPin);
 lockPin=Object.freeze([...lockPin]);""")
    source = replace(source, "'--guardian','--identity-v2']", "'--guardian','--identity-v2','--launch-custody-v1']")
    source = replace(source, "  const ready=await expect();if(ready.status!=='LEASE_READY')throw Error('LEASE_NOT_READY');",
        """  const ready=await expect();if(ready.status!=='LEASE_READY')throw Error('LEASE_NOT_READY');
  if(ready.guardian?.[0]!==guard.pid || ready.lock?.[0]!==lockPin[0] || ready.lock?.[1]!==lockPin[1])
   throw Error('R4_LAUNCH_HANDOFF_READY_SCOPE');""")
    source = replace(source, "  const original={child,stdin:child.stdin,stdout:child.stdout,stderr:child.stderr,pid:child.pid};",
        """  await deliver({guard,child,ready,bound,operation,lockPin});
  const original={child,stdin:child.stdin,stdout:child.stdout,stderr:child.stderr,pid:child.pid};""")
    return source


def main(release, original_adapter):
    for name, source in [("guardian-with-handoff.py", guardian(release)),
                         ("original-parent-adapter-candidate.cjs", adapter(original_adapter))]:
        with (ROOT / name).open("xb") as file:
            file.write(source.encode("utf-8"))


if __name__ == "__main__":
    main(*sys.argv[1:])
