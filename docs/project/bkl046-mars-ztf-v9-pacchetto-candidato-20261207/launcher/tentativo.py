"""Run the scientific parent stages only under an already-bound R4 admission."""
from pathlib import Path
from hashlib import sha256

from conferma import require
from rilascio import R4Release

ROOT=Path(__file__).parent
HOST_SHA256="ddfc4410fd81089257750d5deeff62733b94e66d503b6a6ec0a8653848844293"


def production_sources():
    candidate=ROOT/"host_nativo.js"
    require(sha256(candidate.read_bytes()).hexdigest()==HOST_SHA256,"ZTF_ATTEMPT_ddfc4410fd81089257750d5deeff62733b94e66d503b6a6ec0a8653848844293")
    return dict(entry=ROOT/"candidata-pjsr.js",handoff=ROOT/"handoff.js",
                confirmer=ROOT/"conferma.js",live=ROOT/"ammissione.js",host=candidate,
                reviewed_host_sha256=HOST_SHA256)


def execute_admitted_parent(science,registered_parent,authority,*,node,title,window_class,seconds):
    """The authority interface must verify the delegated signatures and live R4 scope."""
    require(isinstance(title,str) and title and isinstance(window_class,str) and window_class and
            0<seconds<=30,"ZTF_ATTEMPT_CONFIGURATION")
    descriptor=(ROOT/"descrittore.json").read_bytes()
    application=science.prepare_native(production_sources(),registered_parent,descriptor)
    with application:
        require(authority.bind_prepared_start(science.native_launch.read_prepared_start) is True,
                "ZTF_ATTEMPT_AUTHORITY_BIND")
        science.start_native(authorize=authority.authorize_start,consume=authority.consume_start)
        require(authority.bind_terminal_source(science.terminal.read_transcript,application.observe) is True,
                "ZTF_ATTEMPT_TERMINAL_BIND")
        proof=science.close_native(node=node,title=title,expected_class=window_class,
            authorize=authority.authorize_close,consume=authority.consume_close,seconds=seconds)
        result=science.finish_native(proof,authority.authorize_release)
        require(result.get("originalExitVerified") is True,"ZTF_ATTEMPT_EXIT_EVIDENCE")
        return result


def prepared_release(state, read_authority, *, guardian, parent, witness):
    """Capture the active records while the admitted scientific parent is still live."""
    return R4Release(state=state,authority=read_authority,guardian=guardian,parent=parent,witness=witness)
