"""Assemble the exact per-reservation PJSR source without starting an application."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
from uuid import UUID

PIN = re.compile(r"[a-f0-9]{64}")
ENTRY_PIN = "ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523"
HANDOFF_PIN = "e28402c9fb5cbc7dd738284a2298693d2f20013abedc3a21831052e371dd32c4"
CONFIRM_PIN = "0dba1e20a7e1d38b0f279ad2d1ced9c987e71b25696c66551f7c9826c8f4bcf8"
LIVE_PIN = "7934eba3f0c10644ab0469c20f71367f8932a4b0ea142e21662ef5de0c929bf6"
PIPE = re.compile(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}")
FOOTER = '''
(function(){
   "use strict";
   const host=makeBkl046ZtfNativeHost(config.handoff.root,MarsZtfComponents);
   if(!host || !host.parent || !host.runtime ||
      typeof host.parent.assertCurrentAdmission!=="function" ||
      typeof host.parent.assertPinnedInputs!=="function")
      throw Error("ZTF_NATIVE_HOST");
   const confirm=bindHandoffConfirmation(config.confirmation,MarsZtfComponents);
   let live=null;
   const parent=Object.create(host.parent,{
       assertAuthorizedHandoff:{value:confirm},
       assertCurrentAdmission:{value:function(scope){
           if(host.parent.assertCurrentAdmission(scope)!==true)return false;
           if(live===null)live=bindZtfLiveAdmission(config.nonce,config.liveAdmission,scope,MarsZtfComponents);
           return live.assertCurrentAdmission(scope);
       }}
   });
   let result;
   try {
       result=bindCustodiedZtfHandoff(config.handoff,host.library,parent,host.runtime)();
   } catch(error) {
       if(live!==null)try{live.close();}catch(_){}
       throw error;
   }
   if(live===null)throw Error("ZTF_LIVE_R4_MISSING");
   live.close();
   return result;
})()
'''.lstrip()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def source_bytes(path, expected, limit):
    with Path(path).open("rb") as src:
        body = src.read(limit+1)
    require(0 < len(body) <= limit and digest(body)==expected,"ZTF_SCRIPT_SOURCE_PIN")
    body.decode("utf-8")
    require(not re.search(rb"(?m)^[ \t]*#",body),"ZTF_SCRIPT_INDIRECT_SOURCE")
    return body


def build(*, entry, handoff, confirmer, host, reviewed_host_sha256, receipt, confirmation, nonce, live, live_admission, occupied_endpoints):
    require(isinstance(reviewed_host_sha256,str) and PIN.fullmatch(reviewed_host_sha256),
            "ZTF_SCRIPT_HOST_PIN")
    require(type(receipt) is dict and set(receipt)=={"entrySha256","bindingSha256","resolvedPlanSha256","root"} and
            receipt["entrySha256"]==ENTRY_PIN and
            all(isinstance(receipt[key],str) and PIN.fullmatch(receipt[key])
                for key in ("bindingSha256","resolvedPlanSha256")),"ZTF_SCRIPT_HANDOFF")
    raw_root=receipt["root"]
    require(isinstance(raw_root,str),"ZTF_SCRIPT_ROOT")
    root=PureWindowsPath(raw_root)
    require(root.is_absolute() and root.drive=="O:" and root.as_posix()==raw_root and len(root.parts)>=3 and
            all(part not in {".",".."} and part==part.strip() and not part.endswith(".")
                for part in root.parts[1:]),"ZTF_SCRIPT_ROOT")
    try:
        reservation=UUID(root.name)
    except ValueError as exc:
        raise ValueError("ZTF_SCRIPT_ROOT") from exc
    require(reservation.version==4 and str(reservation)==root.name,"ZTF_SCRIPT_ROOT")
    require(isinstance(nonce,str) and re.fullmatch(r"[a-f0-9]{32}",nonce),"ZTF_SCRIPT_NONCE")
    require(type(confirmation) is dict and set(confirmation)=={"endpoint","receiptSha256"} and
            isinstance(confirmation["receiptSha256"],str) and PIN.fullmatch(confirmation["receiptSha256"]) and
            isinstance(confirmation["endpoint"],str) and PIPE.fullmatch(confirmation["endpoint"]) and
            confirmation["endpoint"].endswith(digest(("BKL046-ZTF-HANDOFF:"+nonce).encode("ascii"))[:32]),
            "ZTF_SCRIPT_CONFIRMATION")
    require(type(live_admission) is dict and set(live_admission)=={"endpoint","tokenSha256"} and
            isinstance(live_admission["tokenSha256"],str) and PIN.fullmatch(live_admission["tokenSha256"]) and
            isinstance(live_admission["endpoint"],str) and PIPE.fullmatch(live_admission["endpoint"]) and
            live_admission["endpoint"].endswith(digest(("BKL046-ZTF-LIVE-R4:"+nonce).encode("ascii"))[:32])
            and live_admission["endpoint"] not in (*occupied_endpoints, confirmation["endpoint"]),
            "ZTF_SCRIPT_LIVE_ADMISSION")
    files=((entry,ENTRY_PIN,256*1024),(handoff,HANDOFF_PIN,64*1024),
           (confirmer,CONFIRM_PIN,64*1024),(live,LIVE_PIN,64*1024),(host,reviewed_host_sha256,256*1024))
    sources=[source_bytes(path,pin,limit) for path,pin,limit in files]
    config=json.dumps(dict(handoff=receipt,confirmation=confirmation,liveAdmission=live_admission,nonce=nonce),ensure_ascii=True,allow_nan=False,
                      sort_keys=True,separators=(",",":")).encode("ascii")
    # Keep the launch data and all reviewed sources inside the same lexical unit.
    body=b"#engine ECMA6\n(function(config){\n"+b"\n;\n".join(sources)+b"\n;\nreturn "+FOOTER.encode()+b"\n})("+config+b");\n"
    return body, {"startupScriptSha256":digest(body),"bytes":len(body),"hostSha256":reviewed_host_sha256,
                  "bindingSha256":receipt["bindingSha256"],"resolvedPlanSha256":receipt["resolvedPlanSha256"]}
