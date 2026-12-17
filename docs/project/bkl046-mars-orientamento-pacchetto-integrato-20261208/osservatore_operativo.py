"""Independently verify and sign the three orientation observations."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path

from ammissione import LiveAdmission
from avvia_sonda import verify_native_image
from canale_osservatore_sonda import serve_observer
from conferma import PIN, require
from consegna_scm import service_endpoints
from evidenze_sonda import OrientationEvidence
from identita_emittente import SERVICE, hold_service_peer
from osserva_permesso import bind_probe_observer
from permessi_sonda import release_request
from pipe_locale import LocalPipe
from preparazione_sonda import observe_preparation
from ricevuta_orientamento import endpoint_for
from sicurezza_canale_sonda import endpoint_attributes
from verifica import OPERATION


def scoped_live_pin(scope, admitted, nonce, token, seconds):
    return LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
                         seconds=seconds,operation=OPERATION,token=token).launch_pin()

def observe_attempt(*, authority, admitted, claim, work, nonce, live_token, configuration,
                    profile_directory, parameters, observer_public, observer_sha256, sign,
                    image_sha256, logon_sid, service_sid, verify_custody, ready):
    require(authority.read() == admitted and admitted["operation"] == OPERATION and
            verify_custody() is True and PIN.fullmatch(live_token) and PIN.fullmatch(image_sha256) and
            PIN.fullmatch(observer_sha256) and type(observer_public) is bytes and
            sha256(observer_public).hexdigest() == observer_sha256, "ZTF_LIVE_OBSERVER_SCOPE")
    work = Path(work)
    scope = dict(operation=OPERATION, reservation=admitted["reservation"], session=admitted["session"],
                 request="orientation-"+nonce, subjectSha256=configuration["subjectSha256"])
    _, address = service_endpoints(nonce)
    live_pin = scoped_live_pin(scope,admitted,nonce,live_token,parameters["seconds"])

    def live():
        return verify_custody() is True and authority.read() == admitted

    with ExitStack() as stack:
        prepare = stack.enter_context(observe_preparation(work=work,read_live=authority.read,admitted=admitted,
            claim=claim,scope=scope,nonce=nonce,profile_directory=profile_directory,
            profile_slot=parameters["profile_slot"],configuration=configuration,seconds=parameters["seconds"],
            live_pin=live_pin))
        observation = None
        start = None

        def read_start():
            nonlocal start
            require(live(), "ZTF_LIVE_OBSERVER_LIVE")
            observed = prepare()
            require(start is None or start == observed, "ZTF_LIVE_OBSERVER_START_DRIFT")
            start = observed
            return dict(observed)

        def evidence():
            nonlocal observation
            require(start is not None and live(), "ZTF_LIVE_OBSERVER_ORDER")
            if observation is None:
                observation = stack.enter_context(OrientationEvidence(work=work,admitted=admitted,claim=claim,
                    read_live=authority.read,verify_image=verify_native_image,script_sha256=start["scriptSha256"],
                    max_arcsec=parameters["max_arcsec"],title=parameters["title"],
                    window_class=parameters["window_class"]))
            return observation

        observer = bind_probe_observer(scope=admitted,claim=claim,read_live=authority.read,read_start=read_start,
            read_close=lambda:evidence().read_close(),read_release=lambda:release_request(evidence().read_release()),
            sign=sign)
        with endpoint_attributes(logon_sid=logon_sid,service_sid=service_sid,service_is_server=False) as attrs:
            listener = stack.enter_context(LocalPipe(address,attrs))
        listener.begin_accept()
        require(live() and ready(address,observer_public,observer_sha256) is True,"ZTF_LIVE_OBSERVER_READY")
        issuer, check = stack.enter_context(hold_service_peer(SERVICE,image_sha256=image_sha256,address=None,
                                                             live=live,seconds=15))
        serve_observer(listener,issuer=issuer,check=check,observe=observer,seconds=parameters["seconds"])
