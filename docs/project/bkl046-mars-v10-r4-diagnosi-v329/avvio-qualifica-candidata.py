"""Owned one-shot PixInsight launch for a no-data marker, under a dedicated R4 lease."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import time
from types import FunctionType, SimpleNamespace

base=Path(__file__).parent.parent
parts={
    base/"BKL046-MARS-roundtrip-protocollo-qualifica-v1"/"protocollo.py":
        "6811e063827d0b6752532d7ecab8213ca3c991ec51767ca2acb2259822d5cb5f",
    base/"BKL046-MARS-roundtrip-ingresso-unico-v1"/"avvio.py":
        "4de54e0d7e03e2fc8277ed1d8f2f2a127353b0f26a7304a9c6987a1b80503e7b",
    Path(__file__).with_name("custode.py"):"61baf6125795557c534ced0c67532cd558751e9cc396e24953415a859a09731e",
}
for path,pin in parts.items():
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(f"Witness pin differs: {path.name}")
sys.path[:0]=[str(p.parent) for p in parts]
from protocollo import OPERATION,source,digest,uuid4_ok
from avvio import (OriginalChildCustody,PI,ASSETS,file_pin,R4_PINS,
                   scoped_start,require_fresh,require_host_reserves,r4,coordinator)
from custode import use_canonical_parent
from preflight import FLAGS
from figlio import OriginalHandleIdentity,same_live_state
from prepara import info,write_once,encode,lock_pins,pinned


def isolated_inventory_scan(r4):
    # Keep both checked R4 inventories and their timeout. The worker must
    # not inherit the authority pipe read concurrently by this parent.
    def run_worker(args, **options):
        return subprocess.run(args, stdin=subprocess.DEVNULL, **options)

    worker = SimpleNamespace(run=run_worker, CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
    inventory = FunctionType(r4.inventory.__code__, {**r4.inventory.__globals__, "subprocess": worker})
    scanner_globals = {**r4.scan_pixinsight.__globals__, "inventory": inventory}
    return FunctionType(r4.scan_pixinsight.__code__, scanner_globals)


scan_pixinsight = isolated_inventory_scan(r4)


class Qualification:
    """The owner retains process and source handles until verified ordinary exit."""
    def __init__(self):
        self.attempted=False
        self.locks=None
        self.directory=None
        self.owner=OriginalChildCustody()
        self.handle=None

    def _start(self,*,grant,ack,session,guard,permit,authority_nonce,claim_sha,marker_nonce,
               work_root,storage_pin,custodian_package):
        if self.attempted:
            raise ValueError("MARS_UI_START_ALREADY_ATTEMPTED")
        self.attempted=True
        reservation=grant["reservation"]
        if (grant["operation"]!=OPERATION or grant["milestone"]!="BKL-046" or
            not uuid4_ok(reservation) or ack["pid"]!=os.getpid() or
            type(session) is not int or session<=0 or os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED"):
            raise ValueError("MARS_UI_START_BINDING")
        scoped_start(permit,grant,authority_nonce,claim_sha)
        raw=source(reservation,marker_nonce)
        image=Path(PI)
        for name,pin in R4_PINS.items():
            file_pin(coordinator/name,pin)
        for path in (image,image.with_name("Qt6Core.dll")):
            file_pin(path,ASSETS[path])
        identity=info(work_root,True)
        if work_root.drive!="O:" or identity[:3]!=storage_pin or info(Path(work_root.anchor),True)[0]!=identity[0]:
            raise ValueError("MARS_UI_STORAGE_PIN")
        if guard() is not True:
            raise ValueError("MARS_UI_R4_AUTHORITY")
        if scan_pixinsight():
            raise ValueError("MARS_UI_ALREADY_RUNNING")
        for name,pin in lock_pins.items():
            pinned(custodian_package/name,pin)
        sys.path.insert(0,str(custodian_package))
        from tools.scientific_transients.native_read_locks import NativeReadLocks
        self.directory=work_root/reservation
        self.directory.mkdir()
        run_id=info(self.directory,True)
        def confirm():
            if guard() is not True or info(work_root,True)!=identity or info(self.directory,True)!=run_id:
                raise ValueError("MARS_UI_AUTHORITY_OR_STORAGE_CHANGED")
        confirm()
        script=self.directory/"qualifica.js"
        write_once(script,raw)
        self.locks=NativeReadLocks([dict(path=script.as_posix(),sha256=digest(raw),byteLength=len(raw))],guard=confirm)
        temp=self.directory/"tmp"
        temp.mkdir()
        argv=[str(image),*FLAGS,"-r="+str(script)]
        write_once(self.directory/"start-intent.json",encode(dict(reservation=reservation,operation=OPERATION,
            sourceSha256=digest(raw),argv=argv,claimSha256=claim_sha)))
        with (self.directory/"stdout.txt").open("xb") as out,(self.directory/"stderr.txt").open("xb") as err:
            self.locks.verify()
            if scan_pixinsight():
                raise ValueError("MARS_UI_ALREADY_RUNNING")
            require_host_reserves("PARENT_IMMEDIATELY_BEFORE_NATIVE_CREATE")
            confirm()
            require_fresh(permit)
            self.owner.launch(argv,cwd=self.directory,stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                              env=dict(os.environ,TMP=str(temp),TEMP=str(temp)))
            self.handle=OriginalHandleIdentity(self.owner,profile="header-native")
            observed,child_session=same_live_state(self.handle)
            if child_session!=session or int(observed["creationFiletime"])<=int(ack["creationFiletime"]):
                raise ValueError("MARS_UI_CHILD_SCOPE")
            return dict(pid=observed["pid"],creationFiletime=observed["creationFiletime"],
                        session=child_session,parentPid=ack["pid"],imageSha256=observed["imageSha256"],
                        sourceSha256=digest(raw),reservation=reservation,nonce=marker_nonce)

    def start(self,*,grant,ack,guardian_pid,authority_guard,**kwargs):
        """Admission and the authenticated START permit precede this entry."""
        # Keep the canonical R4 observation open for the entire qualification.
        if not hasattr(self,"lease"):
            from contextlib import ExitStack
            self.lease=ExitStack()
        checked=self.lease.enter_context(use_canonical_parent(ack,grant,guardian_pid))
        def guard():
            return checked() is True and authority_guard(grant["reservation"]) is True
        return self._start(grant=grant,ack=ack,guard=guard,**kwargs)
