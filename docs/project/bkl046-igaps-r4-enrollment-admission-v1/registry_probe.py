"""Read R4 replica evidence using the same Windows handle verifier as the candidate."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from collaudo import load,COORD_SHA,COLLECT_SHA,BINDING_SHA

coordinator,helpers,lease,root=map(Path,sys.argv[1:5])
ack=json.loads(sys.argv[5])
request=json.loads(sys.argv[6])
c=load(coordinator,"r4_verified",COORD_SHA)
load(helpers/"guardian_binding.py","guardian_binding",BINDING_SHA)
col=load(helpers/"collect_guardian_binding.py","collector",COLLECT_SHA)
w=load(lease,"lease_witness","72a3b3f075e11005506d0ed8e7b0f40b61925fc391f73acffaad794995e0be6b")
assert root.name=="state-replica" and ack["callerPid"]==os.getppid()
initial=col.record(col.read_stable(root/"active.json")[0],col.ACTIVE_FIELDS)
guard=initial["coordinatorPid"]
active,acquired,original=col.read_records(root,guard)
facts=dict(request,reservation=initial["reservation"],pid=ack["pid"],creationFiletime=ack["creationFiletime"],
           operatorPid=ack["callerPid"],guardianPid=guard,commonR4ManifestSha256=w.MANIFEST,
           activeSha256=sha256(active[0]).hexdigest(),originalSha256=sha256(original[0]).hexdigest(),
           admissionBindingSha256="0"*64)
with w.LeaseWitness(root,facts,col,col.ProcessObservers(c.toolhelp)):
    print(json.dumps({k:facts[k] for k in ("operation","commonR4ManifestSha256","reservation",
        "operatorPid","guardianPid","activeSha256","originalSha256")}|
        {"originalParent":{"pid":ack["pid"],"creationFiletime":ack["creationFiletime"]}}))
