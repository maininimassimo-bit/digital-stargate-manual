"""Render one DECam startup from a scope already observed by the R4 parent."""
from hashlib import sha256
import json
from pathlib import PureWindowsPath
import re
from uuid import UUID

PLAN="51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"
SETTINGS="55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
FRAGMENT="82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499"
GAIA="b93e5311a28d8c48d9e93b34a80a53aeae6d3de8dafda13e83e47977d2302f91"
LIBRARY="79e2c74eda7dd1aad5b1ed799eae7c6e0d4b7b624f52eddd5eff773bb4b2a38b"
R4_MANIFEST="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
OPERATION="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
HEX=re.compile("[0-9a-f]{64}")
SAFE_ID=re.compile("[A-Za-z0-9_-]{1,128}")
FILETIME=re.compile("[1-9][0-9]{0,19}")

def require(value,error):
    if not value:
        raise ValueError(error)

def checked(data,pin):
    require(type(data) is bytes and sha256(data).hexdigest()==pin,"DECAM_ATTEMPT_PIN")
    return json.loads(data)

def assemble(*,plan_raw,settings_raw,fragment,scope,ack,grant,guardian_pid,request,invocations,
             endpoint,nonce,storage_root,observe,render,read):
    """Produce bytes and metadata only. The caller still needs a single-use native start permit."""
    draft=checked(plan_raw,PLAN)
    settings=checked(settings_raw,SETTINGS)
    require(type(fragment) is bytes and sha256(fragment).hexdigest()==FRAGMENT,"DECAM_ATTEMPT_FRAGMENT")
    frozen=dict(scope)
    reservation=frozen["reservation"]
    require(type(reservation) is str and str(UUID(reservation))==reservation and
            frozen["operation"]==OPERATION and type(frozen["session"]) is int and frozen["session"]>0,
            "DECAM_ATTEMPT_SCOPE")
    caller=ack["callerPid"]
    parent=frozen["originalParentPid"]
    filetime=frozen["originalParentFiletime"]
    require(all(type(x) is int and 0<x<2**32 for x in (caller,parent,guardian_pid)) and
            len({caller,parent,guardian_pid})==3 and isinstance(filetime,str) and FILETIME.fullmatch(filetime) and
            ack==dict(status="ORIGINAL_BOUND",pid=parent,creationFiletime=filetime,callerPid=caller),
            "DECAM_ATTEMPT_ACK")
    require((grant["reservation"],grant["operation"],grant["milestone"],grant["guardianPid"],grant["r4ManifestSha256"])==
            (reservation,OPERATION,"BKL-046",guardian_pid,R4_MANIFEST) and
            all(isinstance(grant[key],str) and HEX.fullmatch(grant[key]) for key in ("activeSha256","originalSha256")),
            "DECAM_ATTEMPT_GRANT")
    require(isinstance(request,str) and SAFE_ID.fullmatch(request) and
            set(invocations)=={"Orion","M20"} and len(set(invocations.values()))==2 and
            all(isinstance(x,str) and SAFE_ID.fullmatch(x) for x in invocations.values()) and
            isinstance(nonce,str) and re.fullmatch("[0-9a-f]{32}",nonce),"DECAM_ATTEMPT_REQUEST")
    root=PureWindowsPath(storage_root)
    require(root.is_absolute() and root.drive=="O:" and root.as_posix()==storage_root and ".." not in root.parts,
            "DECAM_ATTEMPT_STORAGE")
    require(observe(frozen) is True,"DECAM_ATTEMPT_NOT_ADMITTED")
    directory=(root/reservation).as_posix()+"/"
    public_scope=dict(reservation=reservation,operation=OPERATION,session=frozen["session"],request=request)
    fields={}
    inputs={}
    for n,field in enumerate(draft["fieldOrder"],1):
        row=draft["fields"][field]
        calibrated=directory+f"stage-{n}-calibrated.xisf"
        model=directory+f"stage-{n}-model.xisf"
        fields[field]=dict(invocation=invocations[field],
            spfc=dict(field=field,inputFits=row["fits"]["path"],inputFitsSha256=row["fits"]["sha256"],
                      outputXisf=calibrated,samples=row["samples"],grayFilterName=row["grayFilterName"],
                      deviceQECurveName=row["deviceQECurveName"]),
            mgc=dict(inputXisf=calibrated,outputXisf=model,databaseTable=draft["databaseTableCandidate"],
                     step=draft["referenceModel"]))
        inputs[field]=dict(fits=row["fits"],binding=dict(inputSha256=row["fits"]["sha256"],
                     catalogSha256=draft["mars"]["sha256"],
                     pixInsightSha256="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"))
    binding=dict(directory=directory,endpoint=endpoint,requestWaitMs=30000,inputs=inputs,
        profile=dict(slot=221,reservation=reservation,settings=settings,settingsSha256=SETTINGS,
                     configuredGaiaSha256=GAIA,descriptorSha256=draft["descriptorSha256"]),
        plan=dict(scope=public_scope,nonce=nonce,descriptorSha256=draft["descriptorSha256"],
                  gaiaPaths=draft["gaiaPaths"],fields=fields),
        authority=dict(reservation=reservation,operation=OPERATION,session=frozen["session"],
                       guardianPid=guardian_pid,parentPid=parent,parentFiletime=filetime,callerPid=caller,
                       activeSha256=grant["activeSha256"],originalSha256=grant["originalSha256"]))
    payload,report=render(read,binding,LIBRARY)
    require(observe(frozen) is True,"DECAM_ATTEMPT_ADMISSION_LOST")
    return payload,binding,report