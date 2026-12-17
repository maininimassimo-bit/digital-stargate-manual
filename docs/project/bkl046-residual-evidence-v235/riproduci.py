"""Exercise the v6 accepted and rejected receipts using two trial locations."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SUBJECT="f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766"
CANDIDATE="d3a18d5925dfce85707f1f549889765203e21d244b35104078c99f94c347b039"
PATCH="5898888273c8bc509786f2053fe23a090d0a68897a45fbb5a9035dda7c195b87"
REQ="649cace1-3343-4c89-8867-56af16c5a219"
RES="cc638d8a-d5cd-4157-8907-3ce9a4dc26d7"
STEM=REQ+"-"+RES

def h(raw):
    return sha256(raw).hexdigest()

NODE_TEST=r"""
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path");
const {createHash}=require("node:crypto");
const [root,h,k]=process.argv.slice(1).map(leaf=>fs.realpathSync.native(leaf));
const {createPublisher,createRejectionPublisher}=require(path.join(root,"publish_archive.cjs"));
const requestId="649cace1-3343-4c89-8867-56af16c5a219", reservation="cc638d8a-d5cd-4157-8907-3ce9a4dc26d7";
const hash=raw=>createHash("sha256").update(raw).digest("hex");
const pack=path.join(root,"numerical.zip"), bytes=Buffer.from("test archive");
fs.writeFileSync(pack,bytes);
const context=Buffer.from(JSON.stringify({requestId,reservation}));
const body=Buffer.from(JSON.stringify({requestId,reservation,archiveSha256:hash(bytes)}));
const roots=[{role:"H_PHYSICAL",path:h,resolved:h},{role:"K_HOSTED_VM",path:k,resolved:k}];
const ticket={requestId,reservation,ticketSha256:"0".repeat(64)},grant={requestId,reservation};
const terminal={requestId,reservation,archivePath:pack,authenticatedNativeExit:true,failurePresent:false,
 numeric:{schema:"BKL046_IGAPS_POSTEXIT_EVIDENCE_V1",requestId,reservation,numericAccepted:true,failedPhases:0,
 comparisons:3990,images:2660,releaseAuthorized:false,contextSha256:hash(context),
 envelopeSha256:hash(body),archiveSha256:hash(bytes)}};
assert.throws(()=>createRejectionPublisher(roots)({ticket,grant,terminal}),/IGAPS_ARCHIVE_BINDING/);
const accepted=createPublisher(roots)({ticket,grant,terminal});
terminal.numeric={...terminal.numeric,numericAccepted:false,failedPhases:1};
const evidence={"postexit-context.json":context,
  "postexit-envelope.json":Buffer.from(JSON.stringify({bodyBase64:body.toString("base64"),signature:"fixture"})),
  "postexit-proof.json":Buffer.from(JSON.stringify(terminal.numeric))};
terminal.evidence=Object.fromEntries(Object.entries(evidence).map(([leaf,raw])=>{
  fs.writeFileSync(path.join(root,leaf),raw);
  return [leaf,hash(raw)];
}));
const rejected=createRejectionPublisher(roots)({ticket,grant,terminal});
assert.notEqual(accepted.receiptSha256,rejected.receiptSha256);
process.stdout.write(JSON.stringify({archiveSha256:accepted.archiveSha256,
  accepted:accepted.receiptSha256,rejected:rejected.receiptSha256}));
"""

def verify(candidate, patch, node):
    assert h(candidate)==CANDIDATE and h(patch)==PATCH
    with ZipFile(BytesIO(candidate)) as z,ZipFile(BytesIO(patch)) as delta, \
         TemporaryDirectory(dir="O:/",prefix="BKL046-IGAPS-receipt-") as temp, \
         TemporaryDirectory(dir="U:/",prefix="BKL046-IGAPS-receipt-") as other:
        base=Path(temp)
        backup=Path(other)
        unpacked=base/"candidate"
        unpacked.mkdir()
        manifest=z.read("launcher-subject.json")
        assert h(manifest)==SUBJECT
        pins=json.loads(manifest)["memberSha256"]
        for leaf,expected in pins.items():
            assert Path(leaf).name==leaf and h(z.read(leaf))==expected
            (unpacked/leaf).write_bytes(z.read(leaf))
        (unpacked/"test-rejection.cjs").write_bytes(delta.read("test.cjs"))
        (unpacked/"numerico.json").write_bytes(delta.read("numerico.json"))
        fixture=unpacked/"resultado.json"
        run=subprocess.run([str(node),str(unpacked/"test-rejection.cjs"),str(unpacked/"numerico.json"),str(fixture)],
                           capture_output=True,timeout=15,check=True)
        assert json.loads(run.stdout)==json.loads(fixture.read_bytes())==json.loads(delta.read("riscontro.json"))
        left,right=backup/"deposit",base/"deposit"
        left.mkdir()
        right.mkdir()
        produced=subprocess.run([str(node),"-e",NODE_TEST,str(unpacked),str(left),str(right)],
                                capture_output=True,timeout=15)
        if produced.returncode:
            raise ValueError(produced.stderr.decode(errors="replace"))
        receipts=json.loads(produced.stdout)
        scope={"__name__":"archive_readback_exact"}
        readback=unpacked/"archive_readback.py"
        exec(compile(readback.read_bytes(),str(readback),"exec"),scope)
        # The fixture uses its own two roots on the same backing volumes as deployment.
        scope["MOUNTS"]={"H_PHYSICAL":backup.resolve(strict=True),"K_HOSTED_VM":base.resolve(strict=True)}
        left,right=left.resolve(strict=True),right.resolve(strict=True)
        roots={role:{"path":str(path),"identity":scope["root_id"](path)}
               for role,path in (("H_PHYSICAL",left),("K_HOSTED_VM",right))}
        def read(path,pin,limit):
            raw=path.read_bytes()
            assert 0<len(raw)<=limit and h(raw)==pin
            return raw
        reader=scope["PermanentReadback"](roots,read,json.loads)
        binding=dict(requestId=REQ,reservation=RES)
        accepted=dict(archiveSha256=receipts["archiveSha256"],receiptSha256=receipts["accepted"])
        assert reader(binding,accepted)["copiesVerified"]==2
        # Preserve the rejection receipt and use only the fixture names to test the schema check.
        for root in (left,right):
            raw=(root/(STEM+".rejected.receipt.json")).read_bytes()
            assert h(raw)==receipts["rejected"]
            (root/(STEM+".receipt.json")).write_bytes(raw)
        claim=dict(archiveSha256=receipts["archiveSha256"],receiptSha256=receipts["rejected"])
        try:
            reader(binding,claim)
        except ValueError as error:
            assert str(error)=="IGAPS_ARCHIVE_RECEIPT_BINDING"
        else:
            raise AssertionError("rejection receipt accepted by FINISH verifier")
    return dict(subjectSha256=SUBJECT,candidateSha256=CANDIDATE,members=len(pins),
        rejectionReplay=True,acceptedReceiptStillVerified=True,rejectionReceiptRefusedAsFinish=True,
        canonicalAdmissions=0,pixInsightStarts=0,scientificClosures=0)

if __name__=="__main__":
    cand,patch,node,output=map(Path,sys.argv[1:])
    result=verify(cand.read_bytes(),patch.read_bytes(),node)
    with output.open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result))
