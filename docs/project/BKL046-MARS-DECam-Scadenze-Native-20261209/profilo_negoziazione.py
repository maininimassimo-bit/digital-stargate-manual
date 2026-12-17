"""Verify the isolated profile from the original client before publishing Orion."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from time import monotonic

from verifica import check_baseline, check_exports

HEX=re.compile("[0-9a-f]{64}")

def require(value,error):
    if not value:
        raise ValueError(error)

def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")

def digest(data):
    return sha256(data).hexdigest()

def identity(row):
    require(stat.S_ISREG(row.st_mode) and not row.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
            and row.st_nlink==1,"DECAM_PROFILE_PIPE_FILE_TYPE")
    return (row.st_dev,row.st_ino,row.st_birthtime_ns,row.st_size,row.st_mtime_ns)

class ProfilePipe:
    def __init__(self,connection,original_peer,*,directory,scope,settings,settings_sha256,
                 gaia_sha256,fragment_sha256,descriptor_sha256,nonce,factory,csv,curve,assert_custody):
        self._wire=connection
        self._peer=original_peer
        self._root=Path(directory)
        self._scope=dict(scope,nonce=nonce,descriptorSha256=descriptor_sha256)
        require(self._root.is_absolute() and self._root.drive.upper()=="O:" and
                self._root.name==scope["reservation"] and self._root.resolve(strict=True)==self._root and
                digest(settings)==settings_sha256,"DECAM_PROFILE_PIPE_SCOPE")
        parsed=json.loads(settings)
        require(digest(canonical(parsed["gaiaDr3Sp"]))==gaia_sha256 and
                parsed["spectralBinding"]["spectralFragmentSha256"]==fragment_sha256 and
                parsed["consolePayloadRules"]==[],"DECAM_PROFILE_PIPE_SETTINGS")
        self._settings_sha=settings_sha256
        self._settings=settings
        self._gaia_sha=gaia_sha256
        self._fragment_sha=fragment_sha256
        self._factory=factory
        self._csv=csv
        self._curve=curve
        self._check=assert_custody
        self._attempted=False

    def _live(self,deadline):
        require(monotonic()<deadline and self._check() is True,"DECAM_PROFILE_PIPE_AUTHORITY")
        self._peer.check_spfc(self._wire,"Orion")

    def _message(self,schema,extra,deadline):
        self._live(deadline)
        require(self._wire.poll_until(deadline,lambda:self._live(deadline)),"DECAM_PROFILE_PIPE_DEADLINE")
        raw=self._wire.recv_bytes(4096)
        self._live(deadline)
        row=json.loads(raw)
        expected=dict(self._scope,schema=schema,slot=221,**extra(row))
        require(raw==canonical(expected),"DECAM_PROFILE_PIPE_MESSAGE")
        return row,digest(raw)

    def _read(self,name,metadata):
        require(type(metadata) is dict and set(metadata)=={"byteLength","sha256"} and
                type(metadata["byteLength"]) is int and 0<metadata["byteLength"]<=1024**2 and
                isinstance(metadata["sha256"],str) and HEX.fullmatch(metadata["sha256"]),
                "DECAM_PROFILE_PIPE_FILE_PIN")
        path=self._root/name
        expected=identity(path.lstat())
        require(expected[3]==metadata["byteLength"],"DECAM_PROFILE_PIPE_FILE_SIZE")
        with path.open("rb") as stream:
            require(identity(os.fstat(stream.fileno()))==expected,"DECAM_PROFILE_PIPE_FILE_DRIFT")
            raw=stream.read(metadata["byteLength"]+1)
            require(identity(os.fstat(stream.fileno()))==expected,"DECAM_PROFILE_PIPE_FILE_DRIFT")
        require(identity(path.lstat())==expected and len(raw)==metadata["byteLength"] and
                digest(raw)==metadata["sha256"],"DECAM_PROFILE_PIPE_FILE_READBACK")
        return raw

    def _ack(self,request_sha,proof,deadline):
        self._live(deadline)
        raw=canonical(dict(requestSha256=request_sha,proof=proof))
        require(0<len(raw)<=2048,"DECAM_PROFILE_PIPE_ACK")
        self._wire.send_bytes(f"{len(raw):04x}".encode("ascii")+raw)
        self._live(deadline)

    def run(self,*,seconds=20):
        require(not self._attempted and 0<seconds<=60,"DECAM_PROFILE_PIPE_CONSUMED")
        self._attempted=True
        deadline=monotonic()+seconds
        row,pin=self._message("BKL046_DECAM_PROFILE_BEFORE_V1",
            lambda m:dict(before=m["before"],fragment=m["fragment"],configuredGaiaSha256=self._gaia_sha),deadline)
        baseline_pin,fragment_pin=row["before"],row["fragment"]
        before=self._read("filters-before.xspd",baseline_pin)
        fragment=self._read("decam-fragment.xspd",fragment_pin)
        require(digest(fragment)==self._fragment_sha,"DECAM_PROFILE_PIPE_FRAGMENT")
        check_baseline(self._factory,before,fragment,self._csv,self._curve)
        self._ack(pin,True,deadline)

        row,pin=self._message("BKL046_DECAM_PROFILE_AFTER_V1",
            lambda m:dict(after=m["after"],baselineCatalogSha256=digest(before)),deadline)
        readback_pin=row["after"]
        after=self._read("filters-after.xspd",readback_pin)
        spectral=check_exports(self._factory,before,after,fragment,self._csv,self._curve)
        approved=json.loads(self._settings)["spectralBinding"]
        require({key:spectral[key] for key in approved}==approved,"DECAM_PROFILE_PIPE_SPECTRAL")
        self._ack(pin,spectral,deadline)

        _,pin=self._message("BKL046_DECAM_PROFILE_CONFIRM_V1",lambda _:dict(
            settingsSha256=self._settings_sha,configuredGaiaSha256=self._gaia_sha,
            baselineCatalogSha256=spectral["baselineCatalogSha256"],
            readbackCatalogSha256=spectral["readbackCatalogSha256"]),deadline)
        require(self._read("filters-before.xspd",baseline_pin)==before and
                self._read("filters-after.xspd",readback_pin)==after and
                self._read("decam-fragment.xspd",fragment_pin)==fragment,
                "DECAM_PROFILE_PIPE_CONFIRM_DRIFT")
        self._ack(pin,True,deadline)
        return dict(response_csv=self._csv,filters_before=before,filters_after=after,
                    approved_settings=self._settings,approved_settings_sha256=self._settings_sha,
                    configured_gaia=json.loads(self._settings)["gaiaDr3Sp"])
