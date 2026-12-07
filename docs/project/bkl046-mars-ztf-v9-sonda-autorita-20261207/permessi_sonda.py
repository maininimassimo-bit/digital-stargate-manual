"""Route compiled-probe and close evidence through the orientation-only authority."""
from base64 import b64encode
from hashlib import sha256

from autorita_delegata import DelegatedAuthority
from conferma import require,wire


class ProbeAuthority(DelegatedAuthority):
    def __init__(self, process, configuration, *, read_live, read_prepared, read_close, read_exit, fetch_packet):
        self._sources={"preparedStart":read_prepared,"probeClose":read_close,"probeExit":read_exit}
        super().__init__(process,configuration,read_live=read_live,original_window=None,
                         verify_exit=None,fetch_packet=fetch_packet,invocation=None)

    def bind(self):
        return self._rpc("bind")

    def join(self,claim):
        return self._rpc("join",claim)

    def _callback(self,name,args):
        if name in self._sources and args==[]:
            return self._sources[name]()
        return super()._callback(name,args)

    def authorize_close(self,request):
        return self._signed("close",request)

    def authorize_release(self,proof):
        request=dict(action="RELEASE_ORIENTATION_PROBE",reservation=proof["reservation"],
            observationSha256=proof["observationSha256"],claimSha256=proof["claimSha256"],
            proofSha256=sha256(wire(proof)).hexdigest())
        packet=self._fetch_packet(request)
        require(type(packet) is bytes and 0<len(packet)<=24576,"ZTF_PROBE_AUTH_RELEASE_PACKET")
        return self._rpc("release",proof,b64encode(packet).decode("ascii"))
