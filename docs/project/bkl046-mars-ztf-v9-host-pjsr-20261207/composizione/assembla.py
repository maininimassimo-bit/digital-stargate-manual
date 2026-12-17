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
LIVE_PIN = "00002c801a9a35d0af17c6847f1b795904b39a9b83b0211657bd5c9c0be00203"
PIPE = re.compile(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}")
FOOTER = '''
(function(){
   "use strict";
   const host=makeBkl046ZtfNativeHost(config.handoff.root,MarsZtfComponents,config);
   if(!host || !host.parent || !host.runtime || !host.library || typeof host.library.openLocalPipe!=="function" ||
      typeof host.parent.assertCurrentAdmission!=="function" ||
      typeof host.parent.assertPinnedInputs!=="function")
      throw Error("ZTF_NATIVE_HOST");
   const confirm=bindHandoffConfirmation(config.confirmation,host.library);
   let live=null;
   const parent=Object.create(host.parent,{
       assertAuthorizedHandoff:{value:confirm},
       assertCurrentAdmission:{value:function(scope){
           if(host.parent.assertCurrentAdmission(scope)!==true)return false;
           if(live===null)live=bindZtfLiveAdmission(config.nonce,config.liveAdmission,scope,host.library);
           return live.assertCurrentAdmission(scope);
       }}
   });
   const configured=bindZtfConfiguredHost(config.handoff.root,host.library,parent,config);
   const remainsIsolated=bindZtfNativeProfile(CoreApplication,config.nativeProfile,
       evidence=>live!==null && live.assertProfileCustody(evidence)===true);
   const runtime=Object.create(host.runtime,{remainsIsolated:{value:remainsIsolated}});
   let result;
   try {
       result=bindCustodiedZtfHandoff(config.handoff,configured.library,configured.parent,runtime)();
   } catch(error) {
       try{configured.close();}catch(_){}
       if(live!==null)try{live.close();}catch(_){}
       throw error;
   }
   if(live===null)throw Error("ZTF_LIVE_R4_MISSING");
   try{configured.close();}finally{live.close();}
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


SOURCE_PINS = {
    "profilo_nativo.js":"c73b88d8b938809f746d4cea02a010ac606860c1a1649ac0f7c96d9ed17eee60",
    "gaia_hooks.js":"ec456c6c7bf2fa2016ee29f6e772d157922a464dc6223fb096265a5d37105880",
    "spfc_hooks.js":"784aac82a57a358a15fbd01bf388015fc1eaf592a83e5ff43f69cad3b5815218",
    "spfc_trasporto.js":"28ca9fc7ce0278ef2d413fe3b119d44cc289be16a6bfd404102a790802ffc969",
    "mars_hooks.js":"20d8a65286c83aad2d86344dea21ac189d39cd6a23e90347898a4deaad9c5431",
    "trasporto_scientifico.js":"3805dc8ae030319e25c19d2c29f06c9c91ca6971f66c1502c33d0088bb8fe067",
    "verifica_dn.js":"0bc9ea9336eec6812b23a3355de618f680d10c3ee0f0c2e18680d5220f8e8e35",
    "scientific_hooks.js":"1a60d069f853a7e932b9f527ee85b92af8c7f84e0c55564d5c314c375025b89b",
    "identita.js":"8532015eeeeb1eab957b2cb46626093a2ba18a3555466582a7fe7c6132302593",
    "pixel_orion.js":"ab07341b80fc1fec7ac85d90b91e9d89f576e9e78033ed45e8a7a382292e4f80",
    "working_orion.js":"c150db703eac7361006d8741d598b3efc67b47b7163e86ef6334d7d3eab731f9",
    "orion_host.js":"619eec021118ad42f06f6a324bffaec73c4602551861f5b21fb397c46f248b09",
    "lettura_pjsr.js":"58a51cb681e9cb008893627d6279a43920ea734e3a16388f93a45b41e862403f",
    "m20_capture.js":"0091fb8a90eab42a87946e234a78e908a704b66409030cae14e54a5c4389d32d",
    "host_configurato.js":"a442c6256f138170fb6452198509b9a61d37dee0210211620473a813ee500f16",
}


def wire(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


def validate_channels(channels, *, plan, nonce, confirmation, live_admission):
    require(type(channels) is dict and set(channels)=={"terminal","xspd","gaia","spfc","mars","identity","orion"},
            "ZTF_SCRIPT_CHANNELS")
    endpoints=[channels["terminal"],channels["xspd"],confirmation["endpoint"],live_admission["endpoint"]]
    require(endpoints[:2]==[plan["endpoint"],plan["xspdEndpoint"]] and
            all(isinstance(endpoint,str) and PIPE.fullmatch(endpoint) for endpoint in endpoints),
            "ZTF_SCRIPT_CHANNEL_PLAN")
    tokens=[]
    def add(pin,protocol,field=None):
        require(type(pin) is dict and set(pin)=={"endpoint","tokenSha256"} and
                isinstance(pin["endpoint"],str) and PIPE.fullmatch(pin["endpoint"]) and
                isinstance(pin["tokenSha256"],str) and PIN.fullmatch(pin["tokenSha256"]),
                "ZTF_SCRIPT_CHANNEL_PIN")
        material=f"BKL046-ZTF-{protocol}:"+(field+":" if field else "")+nonce
        require(pin["endpoint"].endswith(digest(material.encode("ascii"))[:32]),"ZTF_SCRIPT_CHANNEL_DERIVATION")
        endpoints.append(pin["endpoint"])
        tokens.append(pin["tokenSha256"])
    add(channels["gaia"],"GAIA")
    add(channels["orion"],"ORION","Orion")
    for group in ("spfc","mars","identity"):
        require(type(channels[group]) is dict and set(channels[group])=={"Orion","M20"},"ZTF_SCRIPT_CHANNEL_FIELDS")
        for field in ("Orion","M20"):
            add(channels[group][field],group.upper(),field)
    require(len(set(endpoints))==12 and len(set([*tokens,live_admission["tokenSha256"]]))==len(tokens)+1,
            "ZTF_SCRIPT_CHANNEL_ALIAS")


def build(*, entry, handoff, confirmer, host, reviewed_host_sha256, receipt, confirmation, nonce, live, live_admission, resolved_plan, channels, native_profile):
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
    require(type(resolved_plan) is bytes and 0<len(resolved_plan)<=128*1024 and
            digest(resolved_plan)==receipt["resolvedPlanSha256"],"ZTF_SCRIPT_CHANNEL_PLAN_PIN")
    plan=json.loads(resolved_plan)
    require(wire(plan)==resolved_plan and plan["signedBindingSha256"]==receipt["bindingSha256"] and
            plan["nonce"]==nonce,"ZTF_SCRIPT_CHANNEL_PLAN_PIN")
    require(type(live_admission) is dict and set(live_admission)=={"endpoint","tokenSha256"} and
            isinstance(live_admission["tokenSha256"],str) and PIN.fullmatch(live_admission["tokenSha256"]) and
            isinstance(live_admission["endpoint"],str) and PIPE.fullmatch(live_admission["endpoint"]) and
            live_admission["endpoint"].endswith(digest(("BKL046-ZTF-LIVE-R4:"+nonce).encode("ascii"))[:32])
            and live_admission["endpoint"] not in (plan["endpoint"],plan["xspdEndpoint"],confirmation["endpoint"]),
            "ZTF_SCRIPT_LIVE_ADMISSION")
    validate_channels(channels,plan=plan,nonce=nonce,confirmation=confirmation,live_admission=live_admission)
    files=((entry,ENTRY_PIN,256*1024),(handoff,HANDOFF_PIN,64*1024),
           (confirmer,CONFIRM_PIN,64*1024),(live,LIVE_PIN,64*1024),(host,reviewed_host_sha256,256*1024))
    files+=tuple((Path(__file__).parent/name,pin,64*1024) for name,pin in SOURCE_PINS.items())
    sources=[source_bytes(path,pin,limit) for path,pin,limit in files]
    require(type(native_profile) is dict and set(native_profile)=={"configDirectory","reservation","slot"} and
            native_profile["reservation"]==plan["scope"]["reservation"]==root.name and
            type(native_profile["slot"]) is int and 2<=native_profile["slot"]<=256 and
            native_profile["slot"]==plan["xspd"]["slot"] and
            type(native_profile["configDirectory"]) is str,"ZTF_SCRIPT_PROFILE_PIN")
    profile_dir=PureWindowsPath(native_profile["configDirectory"])
    require(profile_dir.is_absolute() and len(profile_dir.drive)==2 and len(profile_dir.parts)>1 and
            profile_dir.as_posix()==native_profile["configDirectory"] and ".." not in profile_dir.parts,
            "ZTF_SCRIPT_PROFILE_PATH")
    config=wire(dict(handoff=receipt,confirmation=confirmation,liveAdmission=live_admission,nonce=nonce,
                     channels=channels,nativeProfile=native_profile))
    # Keep the launch data and all reviewed sources inside the same lexical unit.
    body=b"#engine ECMA6\n(function(config){\n"+b"\n;\n".join(sources)+b"\n;\nreturn "+FOOTER.encode()+b"\n})("+config+b");\n"
    require(len(body)<=512*1024,"ZTF_SCRIPT_SIZE")
    return body, {"supervisorChannelsSha256":digest(wire(channels)),"startupScriptSha256":digest(body),"bytes":len(body),"hostSha256":reviewed_host_sha256,
                  "bindingSha256":receipt["bindingSha256"],"resolvedPlanSha256":receipt["resolvedPlanSha256"]}
