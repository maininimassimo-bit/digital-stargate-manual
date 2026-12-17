"""Run the original R4 orientation parent with the attested SCM issuer."""
from contextlib import ExitStack

from avvia_sonda import run_from_handoff
from conferma import require
from consegna_scm import service_endpoints
from dispatch_padre import parent_dispatch_reader
from identita_emittente import open_issuer


def run_parent(stream, reply, *, state, work_base, configuration, parameters,
               profile_directory, bridge, image_sha256, verify_custody, verify_capacity):
    with ExitStack() as stack:
        channel = None
        read = parent_dispatch_reader(stream,configuration=configuration,parameters=parameters,
                                      verify_custody=verify_custody)

        def dispatch(authority, admitted, work, claim):
            nonlocal channel
            attempt = read(authority,admitted,work,claim)
            address, _ = service_endpoints(attempt["nonce"])

            def live():
                return verify_custody() is True and authority.read() == admitted

            require(channel is None and live(), "ZTF_PARENT_ISSUER_STATE")
            channel = stack.enter_context(open_issuer(address,image_sha256=image_sha256,live=live))
            return attempt

        def fetch_packet(request):
            require(channel is not None, "ZTF_PARENT_ISSUER_ABSENT")
            return channel(request)

        def fetch_release(request, proof):
            require(channel is not None, "ZTF_PARENT_ISSUER_ABSENT")
            return channel.release(request,proof)

        return run_from_handoff(stream,reply,state=state,work_base=work_base,read_dispatch=dispatch,
                                profile_directory=profile_directory,bridge=bridge,fetch_packet=fetch_packet,
                                verify_capacity=verify_capacity,fetch_release_packet=fetch_release)
