"""Pure post-exit verification. The caller supplies separately authenticated pins."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

INPUT_PIN="cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9"
PIXINSIGHT="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
OPERATION="BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001"
HEX=re.compile("[0-9a-f]{64}")
UUID4=re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
LINK=("operation","requestId","reservation","subjectSha256","admissionBindingSha256",
      "inputManifestSha256","pixInsightSha256","process")
OBSERVED=("pid","creationFiletime","sessionId","windowId")
MAX_ARCHIVE=48*1024*1024


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def parse(raw,cap):
    def unique(pairs):
        obj={}
        for key,value in pairs:
            need(key not in obj,"POSTEXIT_DUPLICATE_FIELD")
            obj[key]=value
        return obj
    need(type(raw) is bytes and 0<len(raw)<=cap,"POSTEXIT_BYTES_LIMIT")
    return json.loads(raw,object_pairs_hook=unique)


def pinned(raw,sha,cap,label):
    need(type(sha) is str and HEX.fullmatch(sha) and digest(raw)==sha,label)
    return parse(raw,cap)


def time(value):
    observed=datetime.fromisoformat(value)
    need(observed.utcoffset()==timezone.utc.utcoffset(observed),"POSTEXIT_TIMEZONE")
    return observed


def process_valid(value):
    return (type(value) is dict and set(value)==set(OBSERVED)
        and type(value["pid"]) is int and 0<value["pid"]<2**32
        and type(value["sessionId"]) is int and 0<value["sessionId"]<2**32
        and type(value["creationFiletime"]) is str
        and re.fullmatch("[1-9][0-9]{14,19}",value["creationFiletime"])
        and type(value["windowId"]) is str and re.fullmatch("0x[0-9a-f]{1,16}",value["windowId"]))


def verify(context_raw,context_sha,envelope_raw,envelope_sha,archive,kit,compare,*,failure_present):
    need(failure_present is False,"POSTEXIT_FAILURE_RECORD_PRESENT")
    context=pinned(context_raw,context_sha,8192,"POSTEXIT_CONTEXT_PIN")
    receipt=pinned(envelope_raw,envelope_sha,8192,"POSTEXIT_ENVELOPE_PIN")
    need(context["schema"]=="BKL046_IGAPS_POSTEXIT_CONTEXT_V1" and
         receipt["schema"]=="BKL046_IGAPS_POSTEXIT_ENVELOPE_V1","POSTEXIT_SCHEMA")
    need(context["operation"]==OPERATION and context["inputManifestSha256"]==INPUT_PIN and
         context["pixInsightSha256"]==PIXINSIGHT and process_valid(context["process"]) and
         all(type(context[k]) is str and UUID4.fullmatch(context[k]) for k in ("requestId","reservation"))
         and all(type(context[k]) is str and HEX.fullmatch(context[k]) for k in
                  ("subjectSha256","admissionBindingSha256","activeSha256","originalSha256")),
         "POSTEXIT_CONTEXT_DOMAIN")
    need(all(receipt[key]==context[key] for key in LINK),"POSTEXIT_CONTEXT_BINDING")
    observed=receipt["exit"]
    need(all(observed[k]==context["process"][k] and type(observed[k]) is type(context["process"][k])
             for k in OBSERVED),"POSTEXIT_NATIVE_IDENTITY")
    need(type(observed["code"]) is int and observed["code"]==0 and
         observed["normalClose"] is True and observed["sameHandle"] is True,"POSTEXIT_NATIVE_EXIT")
    need(receipt["activeSha256"]==context["activeSha256"] and
         receipt["originalSha256"]==context["originalSha256"] and
         receipt["originalParentStillOwned"] is True and receipt["reservationStillHeld"] is True,
         "POSTEXIT_LEASE_BINDING")
    need(time(context["startedUtc"])<=time(receipt["sealedUtc"])<=time(observed["closedUtc"])
         <=time(observed["exitedUtc"])<=time(receipt["observedUtc"]),"POSTEXIT_TIME_ORDER")
    need(0<len(archive)<=MAX_ARCHIVE and type(receipt["archiveBytes"]) is int and
         receipt["archiveBytes"]==len(archive) and receipt["archiveSha256"]==digest(archive),
         "POSTEXIT_ARCHIVE_PIN")
    with ZipFile(BytesIO(archive)) as z, TemporaryDirectory(prefix="bkl046-igaps-postexit-") as tmp:
        names=z.namelist()
        metadata=("binding.json","numerical-seal.json","numerical/uscite.json")
        need(len(names)==2663 and len(set(names))==len(names) and set(metadata)<=set(names),
             "POSTEXIT_ARCHIVE_SET")
        def member(name,cap):
            need(0<z.getinfo(name).file_size<=cap,"POSTEXIT_MEMBER_LIMIT")
            return z.read(name)
        bound_raw=member(metadata[0],4096)
        bound=parse(bound_raw,4096)
        need(all(bound[k]==context[k] for k in LINK if k in
                 ("requestId","reservation","subjectSha256","admissionBindingSha256","inputManifestSha256")) and
                 bound["pid"]==context["originalParent"]["pid"] and
                 bound["creationFiletime"]==context["originalParent"]["creationFiletime"],
                 "POSTEXIT_STORAGE_BINDING")
        seal_raw=member(metadata[1],4096)
        need(digest(seal_raw)==receipt["sealSha256"],"POSTEXIT_SEAL_PIN")
        seal=parse(seal_raw,4096)
        inventory_raw=member(metadata[2],1048576)
        need(seal==dict(schema="BKL046_IGAPS_NUMERICAL_SEAL_V1",bindingSha256=digest(bound_raw),
            manifestSha256=digest(inventory_raw),images=2660),"POSTEXIT_SEAL")
        inventory=parse(inventory_raw,1048576)
        expected={r["name"]:r for r in inventory["images"]}
        need(len(expected)==len(inventory["images"])==2660 and
             all(re.fullmatch("[a-zA-Z0-9-]+[.]f32",name) for name in expected) and
             set(names)==set(metadata)|{"numerical/"+n for n in expected},"POSTEXIT_MEMBER_SET")
        isolated=Path(tmp)
        with (isolated/"uscite.json").open("xb") as f:
            f.write(inventory_raw)
        for n,r in expected.items():
            raw=member("numerical/"+n,15376)
            need(len(raw)==r["bytes"]==15376 and digest(raw)==r["sha256"],"POSTEXIT_MEMBER_PIN")
            with (isolated/n).open("xb") as f:
                f.write(raw)
        result=compare(kit,isolated)
    need(result["images"]==2660 and result["varianceComparisons"]==3990,"POSTEXIT_NUMERIC_COVERAGE")
    return dict(schema="BKL046_IGAPS_POSTEXIT_EVIDENCE_V1",
        requestId=context["requestId"],reservation=context["reservation"],
        numericAccepted=result["allPassed"] is True,failedPhases=result["failures"],
        comparisons=result["varianceComparisons"], images=result["images"],
        contextSha256=context_sha,envelopeSha256=envelope_sha,archiveSha256=digest(archive),
        nativeOriginIndependentlyAttested=False,releaseAuthorized=False,scientificClosure=False)
