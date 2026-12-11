"""Run the scientific parent stages only under an already-bound R4 admission."""
from pathlib import Path
from hashlib import sha256

from autorita_delegata import DelegatedAuthority
from conferma import require
from capacita_avvio import prelaunch_capacity
from finestra_nativa import describe
from identita_nativa import bind_original_reader,publish_original
from pipe_firmatario import production_channel
from rilascio import R4Release

ROOT=Path(__file__).parent
HOST_SHA256="ddfc4410fd81089257750d5deeff62733b94e66d503b6a6ec0a8653848844293"


def production_sources():
    candidate=ROOT/"host_nativo.js"
    require(sha256(candidate.read_bytes()).hexdigest()==HOST_SHA256,"ZTF_ATTEMPT_HOST_PIN")
    return dict(entry=ROOT/"candidata-pjsr.js",handoff=ROOT/"handoff.js",
                confirmer=ROOT/"conferma.js",live=ROOT/"ammissione.js",host=candidate,
                reviewed_host_sha256=HOST_SHA256)


def execute_admitted_parent(science,registered_parent,authority,*,node,title,window_class,seconds,publish=None,check_capacity=None):
    """The authority interface must verify the delegated signatures and live R4 scope."""
    require(isinstance(title,str) and title and isinstance(window_class,str) and window_class and
            0<seconds<=30,"ZTF_ATTEMPT_CONFIGURATION")
    descriptor=(ROOT/"descrittore.json").read_bytes()
    application=science.prepare_native(production_sources(),registered_parent,descriptor)
    with application:
        require(authority.bind_prepared_start(science.native_launch.read_prepared_start) is True,
                "ZTF_ATTEMPT_AUTHORITY_BIND")
        def verify_capacity():
            if check_capacity is not None:
                require(check_capacity() is True,"ZTF_CAPACITY_PRELAUNCH")

        def authorize(request):
            verify_capacity()
            return authority.authorize_start(request)

        def consume(permission,request):
            verify_capacity()
            return authority.consume_start(permission,request)

        science.start_native(authorize=authorize,consume=consume)
        if publish is not None:
            publish(application.observe())
        require(authority.bind_terminal_source(science.terminal.read_transcript,application.observe) is True,
                "ZTF_ATTEMPT_TERMINAL_BIND")
        proof=science.close_native(node=node,title=title,expected_class=window_class,
            authorize=authority.authorize_close,consume=authority.consume_close,seconds=seconds)
        result=science.finish_native(proof,authority.authorize_release)
        require(result.get("originalExitVerified") is True,"ZTF_ATTEMPT_EXIT_EVIDENCE")
        return result


def execute_with_signer(science,authority,admitted,claim,*,work,server,bridge,configuration,
                        node,invocation,title,window_class,seconds):
    """Run the exact admitted parent, connecting the signer only after native preparation."""
    channel=None
    require(authority.read()==admitted,"ZTF_SCIENCE_PARENT_SIGNER_ADMISSION")
    published=None
    read_original=bind_original_reader(work,authority)

    def publish(original):
        nonlocal published
        require(published is None,"ZTF_SCIENCE_PARENT_SIGNER_REPLAY")
        publish_original(work,authority,original)
        published=read_original()
        require(published==original,"ZTF_SCIENCE_PARENT_SIGNER_ORIGINAL")

    def get_packet(request):
        nonlocal channel
        if channel is None:
            channel=production_channel(server,scope=admitted,claim=claim,read_live=authority.read)
        return channel.request(request)

    def verify_window(hwnd):
        app=science.application
        original=app.observe()
        window=describe(hwnd,original["pid"])
        require(window["title"]==title and window["windowClass"]==window_class and
            authority.read()==admitted and app.observe()==original==read_original(),"ZTF_SCIENCE_PARENT_SIGNER_WINDOW")
        return dict(original,hwnd=hwnd,originalHandleVerified=True)

    def verify_exit(proof):
        exit_facts=science.application.verify_exit()
        return (published is not None and exit_facts["session"]==admitted["session"]==published["session"] and
                exit_facts["pid"]==proof["pid"]==published["pid"] and
                str(exit_facts["creationFiletime"])==proof["creationFiletime"]==published["creationFiletime"] and
                exit_facts["exitCode"]==0 and
                authority.read()==admitted)

    verifier=DelegatedAuthority(bridge,configuration,read_live=authority.read,original_window=verify_window,
        verify_exit=verify_exit,fetch_packet=get_packet,invocation=invocation)
    try:
        require(verifier.join_claim(admitted["reservation"],claim) is True,"ZTF_SCIENCE_PARENT_SIGNER_CLAIM")
        result=execute_admitted_parent(science,authority.original,verifier,node=node,title=title,
            window_class=window_class,seconds=seconds,publish=publish,check_capacity=lambda:prelaunch_capacity(work,authority.state))
        require(verifier.shutdown() is True,"ZTF_SCIENCE_PARENT_SIGNER_SHUTDOWN")
        return result
    finally:
        if channel is not None:
            channel.close()


def prepared_release(state, read_authority, *, guardian, parent, witness, claim_sha256):
    """Capture the active records while the admitted scientific parent is still live."""
    return R4Release(state=state,authority=read_authority,guardian=guardian,parent=parent,witness=witness,
                     claim_sha256=claim_sha256)
