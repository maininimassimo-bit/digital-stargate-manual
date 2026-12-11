"""Close the original application from its custodied terminal transcript."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from time import monotonic

from chiusura import close_native_once
from cattura_finestra import capture_original
from conferma import require, wire
from custodia import write_once
from finestra_nativa import bind_window


READER_PINS={
    "rileggi-terminale.cjs":"3e9bf67c0129e10d2dd658668cf873f4cf0831c8af84d335df97ae7f6ed3597a",
    "lettore.cjs":"5437d6de448db5613a39efbb28fcb1dca7b30c22cec006033589df66e7fdd36c",
}


def read_terminal_attestation(node,transcript,close_scope,original,invocation):
    reader=Path(__file__).parent
    require(all(sha256((reader/leaf).read_bytes()).hexdigest()==digest
                for leaf,digest in READER_PINS.items()), "ZTF_CLOSE_PARENT_READER_PIN")
    packet_pin=sha256(transcript).hexdigest()
    configuration=dict(packetSha256=packet_pin,closeScope=close_scope,
                       originalProcess=original,invocation=invocation)
    verified=run([str(node),str(reader/"rileggi-terminale.cjs")],
        input=wire(dict(transcript=transcript.decode("ascii"),configuration=configuration)),
        capture_output=True,timeout=4)
    require(verified.returncode==0 and 0<len(verified.stdout)<=2048 and not verified.stderr,
            "ZTF_CLOSE_PARENT_TERMINAL_VERIFICATION")
    attestation=json.loads(verified.stdout)

    return attestation


def close_from_parent(*, root, scope, invocation, application, terminal, node, read_live, admitted,
                      title, expected_class, authorize, consume, exit_seconds):
    root=Path(root)
    require(0<exit_seconds<=30, "ZTF_CLOSE_PARENT_CONFIG")
    close_scope=dict(scope)
    original=application.observe()
    require(set(original)=={"pid","creationFiletime","session"} and
            original["session"]==close_scope["session"] and
            all(close_scope[key]==admitted[key] for key in ("operation","reservation","session")),
            "ZTF_CLOSE_PARENT_SCOPE")

    def guard(candidate):
        return candidate==close_scope and read_live()==admitted and application.observe()==original

    require(guard(close_scope),"ZTF_CLOSE_PARENT_ADMISSION")
    transcript=terminal.read_transcript()
    attestation=read_terminal_attestation(node,transcript,close_scope,original,invocation)

    def verify_current():
        require(guard(close_scope),"ZTF_CLOSE_PARENT_ADMISSION")
        require(terminal.read_transcript()==transcript,"ZTF_CLOSE_PARENT_TRANSCRIPT_DRIFT")
        return dict(attestation)

    verify_current()
    window,revalidate=bind_window(application,original,scope=close_scope,title=title,
        expected_class=expected_class,check_admission=guard)
    capture_scope={**original,"hwnd":window["hwnd"],"reservation":close_scope["reservation"],
                   "request":close_scope["request"]}
    read_frame=capture_original(window,revalidate,close_scope)
    frame,metadata=read_frame()
    require(type(frame) is bytes and frame.startswith(b"\x89PNG\r\n\x1a\n") and
            metadata==capture_scope,"ZTF_CLOSE_PARENT_CAPTURE")
    request={**close_scope,**original,"action":"CLOSE_NATURAL","hwnd":window["hwnd"],
             "terminalSha256":attestation["receiptSha256"],"frameSha256":sha256(frame).hexdigest()}

    write_once(root/"close-observed-frame.png",frame)
    write_once(root/"close-observed-window.json",wire(window))

    def wait_exit():
        application.process.wait(timeout=exit_seconds)
        result=application.verify_exit()
        return {**result,"creationFiletime":str(result["creationFiletime"])}

    return close_native_once(root=root,request=request,observe_application=application.observe,
        revalidate_window=revalidate,read_terminal=verify_current,read_frame=read_frame,
        authorize=authorize,consume=consume,wait_exit=wait_exit,deadline=monotonic()+9)
