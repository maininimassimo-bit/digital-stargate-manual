"""Serve exactly three orientation permits to the original R4 parent."""
import json

from canale_osservatore_sonda import ObserverChannel, serve_observer
from conferma import require, wire
from fonte_r4 import from_pairs
from permessi_sonda import ProbeAuthority, release_request
from vault_sonda import ACTIONS


class IssuerChannel:
    """Transport a request, and the complete exit proof for the release only."""
    def __init__(self,address,*,issuer,check):
        self._channel=ObserverChannel(address,observer=issuer,check=check)

    def close(self):
        self._channel.close()

    def __call__(self,request):
        require(request["action"] in ACTIONS[:2],"ZTF_PROBE_ISSUER_REQUEST")
        return self._channel(wire(dict(request=request,proof=None)))

    def release(self,request,proof):
        require(request==release_request(proof),"ZTF_PROBE_ISSUER_EXIT")
        return self._channel(wire(dict(request=request,proof=proof)))


def serve_issuer(pipe,*,parent,read_live,admitted,claim,bridge,configuration,vault,seconds):
    """The observer independently verifies all evidence before any vault read."""
    require(parent.pid==admitted["originalParentPid"] and parent.session==admitted["session"],
            "ZTF_PROBE_ISSUER_PARENT")
    phase=0
    current=None

    def live():
        return read_live()==admitted

    authority=ProbeAuthority(bridge,configuration,read_live=read_live,
        read_prepared=lambda:current["request"],read_close=lambda:current["request"],
        read_exit=lambda:current["proof"],fetch_packet=None,vault=vault)
    require(authority.join(claim) is True,"ZTF_PROBE_ISSUER_CLAIM")

    def issue(raw):
        nonlocal phase,current
        row=json.loads(raw,object_pairs_hook=from_pairs)
        require(type(row) is dict and wire(row)==raw and set(row)=={"request","proof"},
                "ZTF_PROBE_ISSUER_FRAME")
        request,proof=row["request"],row["proof"]
        require(type(request) is dict and request["action"]==ACTIONS[phase] and
                request["reservation"]==admitted["reservation"] and request["claimSha256"]==claim["claimSha256"],
                "ZTF_PROBE_ISSUER_SCOPE")
        require((type(proof) is dict and request==release_request(proof)) if phase==len(ACTIONS)-1
                else proof is None,"ZTF_PROBE_ISSUER_EXIT")
        current=row
        try:
            packet=authority.issue(request)
            phase+=1
            return packet
        finally:
            current=None

    serve_observer(pipe,issuer=parent,check=live,observe=issue,seconds=seconds)
    require(phase==len(ACTIONS) and authority.shutdown() is True,"ZTF_PROBE_ISSUER_COMPLETE")
