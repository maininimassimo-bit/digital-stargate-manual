"""Bind framed photometry readback to visit custody and immutable receipt bytes."""
from hashlib import sha256
import json
import re

from canale_fotometria import PhotometryStage, need
from canale_scientifico import serve_bound_stage, unique


class ResultsStage(PhotometryStage):
    def __init__(self,root,scratch,scope):
        super().__init__(root,scratch)
        self.scope=scope.copy()
        self.pending=None
        self.accepted={}

    def dispatch(self,action,detail):
        if action=="finish":
            need(self.pending is None and set(self.accepted)==self.completed_visits and len(self.accepted)==14,
                 "PHOTO_RESULTS_INCOMPLETE")
            return super().dispatch(action,detail)
        if action=="hold":
            need(self.pending is None and set(self.accepted)==self.completed_visits,
                 "PHOTO_MISSING_PRIOR_RESULT")
        if action not in ("result-start","result-chunk","result-end"):
            return super().dispatch(action,detail)
        need(not self.closed and self.held is None,"PHOTO_RESULT_CUSTODY_STATE")
        field,visit=detail.get("field"),detail.get("visit")
        need((field,visit) in self.completed_visits and (field,visit) not in self.accepted,
             "PHOTO_RESULT_VISIT_ORDER")
        base=dict(field=field,visit=visit)
        if action=="result-start":
            need(self.pending is None and set(detail)=={"field","visit","size","receipt"}
                 and type(detail["size"]) is int and 0<detail["size"]<=32768,"PHOTO_RESULT_HEADER")
            receipt=detail["receipt"]
            need(type(receipt) is dict and set(receipt)=={"field","visit","reservation","request","resultSha256",
                 "tableSha256","verifiedStamps"} and receipt["field"]==field and receipt["visit"]==visit
                 and receipt["reservation"]==self.scope["reservation"] and receipt["request"]==self.scope["request"]
                 and all(re.fullmatch(r"[a-f0-9]{64}",receipt[key]) for key in ("tableSha256","resultSha256"))
                 and type(receipt["verifiedStamps"]) is int and
                 receipt["verifiedStamps"]==self.plans[field]["sharedStars"]*2,"PHOTO_RESULT_RECEIPT")
            self.pending=(base,receipt,detail["size"],bytearray())
            return dict(status="receiving",**base)
        need(self.pending is not None and self.pending[0]==base,"PHOTO_RESULT_NO_HEADER")
        _,receipt,size,data=self.pending
        if action=="result-chunk":
            need(set(detail)=={"field","visit","offset","text"} and type(detail["offset"]) is int
                 and detail["offset"]==len(data) and type(detail["text"]) is str
                 and len(detail["text"])==min(4096,size-len(data)) and len(detail["text"])>0
                 and all(32<=ord(letter)<=126 for letter in detail["text"]),"PHOTO_RESULT_CHUNK")
            data.extend(detail["text"].encode("ascii"))
            return dict(status="chunk",offset=len(data),**base)
        need(detail==base and len(data)==size and sha256(data).hexdigest()==receipt["resultSha256"],
             "PHOTO_RESULT_HASH")
        bound=json.loads(data,object_pairs_hook=unique)
        head=["BKL046_PHOTOMETRY_READBACK_V1",self.scope["operation"],self.scope["reservation"],
              self.scope["request"],field,visit,receipt["tableSha256"]]
        need(type(bound) is list and len(bound)==8 and bound[:7]==head and
             type(bound[7]) is list and [row.get("id") for row in bound[7]]==sorted(self.plans[field]["stars"]),
             "PHOTO_RESULT_BINDING")
        self.accepted[field,visit]=dict(receipt=receipt,records=bound[7])
        self.pending=None
        return dict(status="accepted",sha256=receipt["resultSha256"],**base)


def serve_results(pipe,root,scratch,scope,token,assert_peer_and_admission):
    port=ResultsStage(root,scratch,scope)
    try:
        serve_bound_stage(pipe,protocol="PHOTOMETRY",scope=scope,token=token,live_seconds=90,
                          assert_peer_and_admission=assert_peer_and_admission,dispatch=port.dispatch,
                          completed=lambda:port.closed,max_requests=160)
        return list(port.accepted.values())
    finally:
        port.close()
