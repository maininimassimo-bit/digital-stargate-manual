"""PJSR-facing FITS stage dispatch for the reviewed scientific transport."""
from contextlib import ExitStack
from hashlib import sha256
import json
from uuid import uuid4

from custodia_fits import stage
from canale_scientifico import serve_bound_stage


INPUT = "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json"
PIN = "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272"
ROLES = {"science":"sciimg","mask":"mskimg"}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


class PhotometryStage:
    def __init__(self,root,scratch):
        raw=(root/INPUT).read_bytes()
        need(sha256(raw).hexdigest()==PIN,"PHOTOMETRY_STAGE_INPUT_PIN")
        self.root,self.scratch=root,scratch
        self.plans=json.loads(raw)
        self.closed=False
        self.held=None
        self.completed_visits=set()

    def hold(self,detail):
        need(self.held is None and set(detail)=={"field","visit","pins"},"PHOTOMETRY_HOLD_STATE")
        field,visit=detail["field"],detail["visit"]
        need(field in ("orion","m20") and type(visit) is str and
             visit in self.plans[field]["exposures"] and (field,visit) not in self.completed_visits,
             "PHOTOMETRY_VISIT_SCOPE")
        items={role:self.plans[field]["exposures"][visit][role_name] for role,role_name in ROLES.items()}
        need(detail["pins"]=={role:item["fitsSha256"] for role,item in items.items()},
             "PHOTOMETRY_HOLD_PINS")
        with ExitStack() as stack:
            handles={role:stack.enter_context(stage(self.root,self.scratch,item))
                     for role,item in items.items()}
            key=uuid4().hex
            self.held=(field,visit,key,handles,stack.pop_all())
        return dict(status="held",exchange=key,files={
            role:dict(path=str(obj.path),fitsSha256=obj.fitsSha256) for role,obj in handles.items()})

    def dispatch(self,action,detail):
        need(not self.closed,"PHOTOMETRY_STAGE_CLOSED")
        if action=="hold":
            return self.hold(detail)
        if action=="finish":
            need(detail=={} and self.held is None and len(self.completed_visits)==14,
                 "PHOTOMETRY_STAGE_INCOMPLETE")
            self.closed=True
            return dict(status="finished",visits=14)
        need(self.held is not None and action in ("validate","release"),"PHOTOMETRY_EXCHANGE_STATE")
        field,visit,key,handles,stack=self.held
        need(detail==dict(field=field,visit=visit,exchange=key),"PHOTOMETRY_EXCHANGE_SCOPE")
        need(all(handle.valid() for handle in handles.values()),"PHOTOMETRY_EXCHANGE_HANDLE")
        if action=="validate":
            return dict(status="valid",exchange=key)
        stack.close()
        self.held=None
        self.completed_visits.add((field,visit))
        return dict(status="released",exchange=key)

    def close(self):
        if self.held is not None:
            self.held[4].close()
            self.held=None
        self.closed=True


def serve_photometry(pipe,root,scratch,scope,token,assert_peer_and_admission):
    port=PhotometryStage(root,scratch)
    try:
        return serve_bound_stage(pipe,protocol="PHOTOMETRY",scope=scope,token=token,live_seconds=90,
            assert_peer_and_admission=assert_peer_and_admission,dispatch=port.dispatch,
            completed=lambda:port.closed,max_requests=80)
    finally:
        port.close()
