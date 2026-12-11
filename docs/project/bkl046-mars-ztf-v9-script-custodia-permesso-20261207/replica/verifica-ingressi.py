"""Join the v9 plan resolver to a live, isolated R4 reader and real input handles."""
from contextlib import ExitStack
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

O=Path("O:/")

LOCKS=O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py"
SOURCE=O/"BKL046-MARS-ZTF-V9-Risolutore-R4-20261207"

NODE_CODE=r"""
const fs=require("node:fs"), c=require("node:crypto");
const row=JSON.parse(fs.readFileSync(0,"utf8"));
const bytes=Buffer.from(row.message,"utf8");
if(row.command==="sign"){
    const keys=c.generateKeyPairSync("ed25519");
    const result={publicKey:keys.publicKey.export({type:"spki",format:"der"}).toString("base64"),
        signature:c.sign(null,bytes,keys.privateKey).toString("base64")};
    process.stdout.write(JSON.stringify(result));
}else{
    const key=c.createPublicKey({key:Buffer.from(row.publicKey,"base64"),format:"der",type:"spki"});
    process.stdout.write(JSON.stringify(c.verify(null,bytes,key,Buffer.from(row.signature,"base64"))));
}
"""


def need(ok,error):
    if not ok:
        raise ValueError(error)


def pinned(path,wanted):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==wanted,"R4_PLAN_SOURCE:"+path.name)
    return raw


def encoded(record):
    return json.dumps(record,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))


def crypto(node, command, record, **kwargs):
    result=subprocess.run([str(node),"-e",NODE_CODE],input=encoded(
        dict(command=command,message=encoded(record),**kwargs)).encode(),capture_output=True,timeout=10,
        creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    return json.loads(result.stdout)


def run(agreement, node, live, custody_path, execute):
    from uuid import uuid4
    resolver_path=custody_path.with_name("risolvi.py")
    resolver={}
    exec(compile(pinned(resolver_path,"5ff6a9f5216ed08a5566b7f5541bf4b44f04b1265dc46f52111fe3ea1d9140e6"),
                 str(resolver_path),"exec"),resolver)
    module={}
    exec(compile(pinned(custody_path,"a1a3d55d500873d1d159a4ca5165ca4e7469df10fe3d532af0d282f638000ab9"),
                 str(custody_path),"exec"),module)
    pinned(LOCKS,"8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
    safe,api=runpy.run_path(str(LOCKS))["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
    static=(O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json").read_bytes()
    geometry=(O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/geometria-coni.json").read_bytes()
    material=(O/"BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json").read_bytes()
    atlas=json.loads(material)["mars"]["sha256"]
    expected=json.loads(static)
    admitted=agreement.read()
    prefix=r"\\.\pipe\BKL046-MARS-PIPE-"
    with tempfile.TemporaryDirectory(prefix="plan-admission-",dir=SOURCE) as loc, ExitStack() as stack:
        root=Path(loc)/admitted["reservation"]
        root.mkdir()
        fragment=pinned(O/"BKL046-MARS-ZTF-SPFC-preflight-v1/curva/BKL046-ZTF-r-v1.xspd",
                        resolver["FILTER_FRAGMENT"])
        (root/"ztf-fragment.xspd").write_bytes(fragment)
        scope=dict(**admitted,subjectSha256=expected["subjectSha256"],entrySha256=expected["entrySha256"],
                   request="signed-isolated-fixture",descriptorSha256=resolver["DESCRIPTOR"],nonce=uuid4().hex,workRoot=root.as_posix(),
                   endpoint=prefix+uuid4().hex,xspdEndpoint=prefix+uuid4().hex,profileSlot=221,
                   orientation={field:dict(transform="flipY",pixelCenterOffset=0.5,maxArcsec=0.01)
                                for field in ("Orion","M20")},invocations={"Orion":"orion-fixture","M20":"m20-fixture"})
        signature=crypto(node,"sign",scope)
        def verify(record):
            return crypto(node,"verify",record,**signature) is True
        verified=[]
        held=None
        first_root=safe(root)
        def paths(working, inputs, outputs):
            need(first_root==Path(working) and len(set(outputs))==10,"R4_PLAN_ROOT")
            for output in outputs:
                leaf=Path(output)
                need(leaf.parent==first_root and not leaf.exists(),"R4_PLAN_DESTINATION")
            need(sum(entry["sha256"]==atlas for entry in inputs)==1,"R4_PLAN_ATLAS")
            nonlocal held
            report=json.loads(material)
            sizes={row["sha256"]:row["bytes"] for row in report["gaia"]+[report["mars"]]}
            sizes.update({row["inputFitsSha256"]:row["reference"]["input"]["byteLength"]
                          for row in expected["fields"].values()})
            sizes[resolver["FILTER_FRAGMENT"]]=len(fragment)
            rows=[dict(**row,bytes=sizes[row["sha256"]]) for row in inputs]
            held=module["HeldInputs"](rows,safe_path=safe,api=api,live=live)
            held.acquire()
            verified.extend((Path(row["path"]),row["bytes"]) for row in rows)
            return True

        for changed, row, why in (({**scope,"request":"tampered"},admitted,"ZTF_PLAN_AUTHORITY"),
                                  (scope,{**admitted,"originalSha256":"0"*64},"ZTF_PLAN_R4")):
            try:
                resolver["resolve"](static,geometry,material,admitted=row,run_binding=changed,
                                    verify_signed_launch=verify,verify_paths=paths)
            except ValueError as exc:
                need(str(exc)==why,"R4_PLAN_REFUSAL")
            else:
                raise ValueError("R4_PLAN_NEGATIVE_ACCEPTED")
        foreign={**scope,"descriptorSha256":"1"*64}
        foreign_signature=crypto(node,"sign",foreign)
        def verify_foreign(record):
            return crypto(node,"verify",record,**foreign_signature) is True
        need(verify_foreign(foreign),"R4_FOREIGN_SIGNATURE_FIXTURE")
        try:
            resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=foreign,
                                verify_signed_launch=verify_foreign,verify_paths=paths)
        except ValueError as exc:
            need(str(exc)=="ZTF_PLAN_DESCRIPTOR" and held is None,"R4_FOREIGN_DESCRIPTOR_REFUSAL")
        else:
            raise ValueError("R4_FOREIGN_DESCRIPTOR_ACCEPTED")
        changed={**scope}
        def verify_then_change(record):
            verified=verify(record)
            record["workRoot"]=record["workRoot"]+"-changed"
            return verified
        try:
            resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=changed,
                                verify_signed_launch=verify_then_change,verify_paths=paths)
        except ValueError as exc:
            need(str(exc)=="ZTF_PLAN_BINDING_DRIFT" and held is None,"R4_SIGNED_PLAN_DRIFT_REFUSAL")
        else:
            raise ValueError("R4_SIGNED_PLAN_DRIFT_ACCEPTED")
        child=resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=scope,
                                  verify_signed_launch=verify,verify_paths=paths)
        independently_hashed=sha256(encoded(scope).encode("ascii")).hexdigest()
        need(child["signedBindingSha256"]==independently_hashed,"R4_PLAN_SIGNED_BYTES")
        need(child["scope"]["reservation"]==admitted["reservation"] and agreement.read()==admitted and
             len(verified)==8,"R4_PLAN_RESULT")
        try:
            from tools.scientific_transients.native_read_locks import NativeReadLocks
            custody_source=custody_path.with_name("padre-custodia.py")
            custody_module={}
            exec(compile(pinned(custody_source,"2242be46ede66e6a137cd9f66a11818d0fad6881a50c09d30a14b1cf33884137"),str(custody_source),"exec"),custody_module)
            pjsr=pinned(O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js",
                        custody_module["ENTRY_SHA256"])
            def resolved(row):
                need(encoded(row)==encoded(scope) and verify(row) is True,"R4_HANDOFF_SIGNED_PLAN")
                return child
            prepared=custody_module["PreparedHandoff"](admitted=admitted,signed_binding=scope,pjsr=pjsr,
                resolve=resolved,safe_path=safe,lock_files=NativeReadLocks,assert_live=live,
                verify_storage=lambda directory,identity:directory==first_root)
            try:
                def prepare_permit(pins):
                    expected=dict(operation=admitted["operation"],reservation=admitted["reservation"],
                        session=admitted["session"],action="START_NATIVE",entrySha256=pins["entrySha256"],
                        startupScriptSha256=pins["startupScriptSha256"],bindingSha256=pins["bindingSha256"])
                    signed_permit=crypto(node,"sign",expected)
                    def checked(observed):
                        return observed==pins and live() is True and agreement.read()==admitted and crypto(
                            node,"verify",expected,**signed_permit) is True
                    return checked
                result=execute(held,child,prepared,prepare_permit)
            finally:
                if prepared._state=="READY":
                    prepared.abandon_before_launch()
        finally:
            # A path failure before witness creation can abandon the preflight custody.
            # Once the original child is bound, the chain owns the release after its verified exit.
            if held._state=="HELD":
                held.abandon_before_launch()
        need(held._state=="CLOSED" and result["nativeInputExitBound"] is True,"R4_PLAN_CUSTODY_RESULT")
        return result,dict(signature="Ed25519 laboratory ephemeral",isolatedR4ActualRecords=True,
                    lockedInputFiles=len(verified),bytesRead=sum(length for _,length in verified),
                    alteredBindingRejected=True,alteredOriginalRecordRejected=True,
                    validSignatureForForeignDescriptorRejected=True,
                    verifiedPlanMutationRejected=True,signedBindingSha256=independently_hashed,descriptorSha256=child["launchDescriptorSha256"],
                    scopeMatchedLiveReservation=True,orientationFixture=True,noNativeLaunch=True)
