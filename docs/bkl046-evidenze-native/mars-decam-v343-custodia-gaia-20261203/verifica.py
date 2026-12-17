"""Verify read-only Gaia custody on the exact MARS DECam v343 materials."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import sys

DESCRIPTOR = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
MATERIALS = "6472470207c412d36df3c3280d5a207be30b7bf04d0c1686412bdfc912ceb340"
CUSTODY = "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, expected):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==expected,"PIN:"+path.name)
    return raw


def verify(custody, package, plan, materials, output):
    scope={"__name__":"mars_gaia_custody_exact"}
    exec(compile(pinned(custody,CUSTODY),str(custody),"exec"),scope)
    descriptor=pinned(plan,DESCRIPTOR)
    report=pinned(materials,MATERIALS)
    safe_path,api=scope["load_windows_io"](package)
    state={"live":True}
    held=scope["CatalogCustody"](descriptor=descriptor,descriptor_pin=DESCRIPTOR,
        material_report=report,material_pin=MATERIALS,safe_path=safe_path,api=api,
        assert_scope=lambda:state["live"])
    names=json.loads(descriptor)["gaiaDr3Sp"]
    root=Path(json.loads(report)["gaiaRoot"])
    print("Verifica dei quattro cataloghi dagli handle originali",flush=True)
    held.acquire()
    denied={}
    try:
        fields=held.producer_fields()
        require(fields["descriptorSha256"]==DESCRIPTOR and
                fields["gaiaPaths"]==[(root/row["name"]).as_posix() for row in names],"PRODUCER_SCOPE")
        for row in names:
            # OPEN_EXISTING only. No write operation is issued.
            handle=api.dll.CreateFileW(str(root/row["name"]),0x40000000,7,None,3,0,None)
            if handle not in {None,ctypes.c_void_p(-1).value}:
                api.close(handle)
                raise ValueError("CATALOG_NOT_SHARE_PROTECTED")
            code=ctypes.get_last_error()
            require(code==32,"UNEXPECTED_WRITE_OPEN_RESULT")
            denied[row["name"]]=code
        held.check()
        state["live"]=False
        try:
            held.producer_fields()
        except ValueError as exc:
            require(str(exc)=="GAIA_SCOPE_LOST","UNEXPECTED_SCOPE_REFUSAL")
        else:
            raise ValueError("LOST_SCOPE_ACCEPTED")
    finally:
        held.release(assert_safe_to_release=lambda:True)
    result={"schema":"BKL046_MARS_DECAM_V343_GAIA_CUSTODY_READBACK_V1","descriptorSha256":DESCRIPTOR,
            "materialReportSha256":MATERIALS,"custodyModuleSha256":CUSTODY,
            "verifiedCatalogFiles":names,"bytesVerified":sum(row["byteLength"] for row in names),
            "writeOpenRefusedWin32":denied,"reopenedIdentityVerified":True,
            "lostScopeRefused":True,"authoritySimulated":True,"isolatedProfileBound":False,
            "nativeExecution":False,"canonicalAdmission":False}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    verify(*(Path(x) for x in sys.argv[1:]))
