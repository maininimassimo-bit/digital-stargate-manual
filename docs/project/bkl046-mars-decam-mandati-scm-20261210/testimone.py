"""Use one disposable SCM instance to qualify the DECam Windows transport."""

import csv
import ctypes
from ctypes import wintypes
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
from queue import Queue
import struct
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep


HOME = Path(__file__).resolve().parent
SCM = Path("C:/Program Files/DSG-MARS-v12-Signer/service_scm.py")
SCM_SHA = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
IDENTITY_SHA = "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
CANONICAL = {
    "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs": "2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}


def pinned(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"DECAM_SCM_QUAL_PIN:{file.name}")
    return raw


def canonical(row):
    return json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def publish(file, row):
    temporary = file.with_suffix(".tmp")
    with temporary.open("xb") as stream:
        stream.write(canonical(row))
        stream.flush()
        os.fsync(stream.fileno())
    temporary.rename(file)


def receive(file, seconds=17, *, max_bytes=8192):
    deadline = monotonic() + seconds
    while monotonic() < deadline:
        try:
            with file.open("rb") as stream:
                data=stream.read(max_bytes+1)
        except FileNotFoundError:
            sleep(.07)
            continue
        if not 0 < len(data) <= max_bytes:
            raise ValueError("DECAM_SCM_QUAL_MESSAGE_SIZE")
        row = json.loads(data)
        if data != canonical(row):
            raise ValueError("DECAM_SCM_QUAL_MESSAGE")
        return row
    raise TimeoutError(f"DECAM_SCM_QUAL_TIMEOUT:{file.name}")


def canonical_readback():
    pins = {}
    for leaf, expected in CANONICAL.items():
        file = COORDINATOR / leaf
        try:
            data = pinned(file, expected)
            pins[leaf] = {"sha256": sha256(data).hexdigest(), "byteLength": len(data)}
        except OSError as exc:
            pins[leaf] = {"winError": exc.winerror, "readable": False}
    try:
        info = (COORDINATOR / "state" / "host.lock").stat()
        lock = {"metadataReadable": True, "byteLength": info.st_size}
    except OSError as exc:
        lock = {"metadataReadable": False, "winError": exc.winerror}
    try:
        (COORDINATOR / "state" / "active.json").stat()
        active = "PRESENT"
    except FileNotFoundError:
        active = "ABSENT"
    except OSError:
        active = "INACCESSIBLE"
    return {"files": pins, "lock": lock, "active": active}


def restricted():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi.IsTokenRestricted.argtypes = [wintypes.HANDLE]
    advapi.IsTokenRestricted.restype = wintypes.BOOL
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return bool(advapi.IsTokenRestricted(token))
    finally:
        kernel.CloseHandle(token)


def user_sid():
    utility = Path(os.environ["SystemRoot"]) / "System32/whoami.exe"
    result = subprocess.run([utility, "/user", "/fo", "csv", "/nh"], stdin=subprocess.DEVNULL,
                            capture_output=True, check=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    fields = list(csv.reader(result.stdout.decode("oem").splitlines()))
    if len(fields) != 1 or len(fields[0]) != 2 or not re.fullmatch(r"S-1-(?:[0-9]+-)*[0-9]+", fields[0][1]):
        raise ValueError("DECAM_SCM_QUAL_USER_SID")
    return fields[0][1]


def allow_peer_query(sid):
    """Grant a specific peer read-only access to this disposable process object."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = ctypes.c_void_p

    class Trustee(ctypes.Structure):
        _fields_ = [("multiple", pointer), ("operation", wintypes.DWORD), ("form", wintypes.DWORD),
                    ("type", wintypes.DWORD), ("name", pointer)]

    class Entry(ctypes.Structure):
        _fields_ = [("mask", wintypes.DWORD), ("mode", wintypes.DWORD), ("inherit", wintypes.DWORD),
                    ("trustee", Trustee)]

    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.LocalFree.argtypes = [pointer]
    kernel.LocalFree.restype = pointer
    advapi.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(pointer)]
    advapi.ConvertStringSidToSidW.restype = wintypes.BOOL
    advapi.GetSecurityInfo.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, pointer, pointer,
                                     ctypes.POINTER(pointer), pointer, ctypes.POINTER(pointer)]
    advapi.SetEntriesInAclW.argtypes = [wintypes.ULONG, ctypes.POINTER(Entry), pointer, ctypes.POINTER(pointer)]
    advapi.SetSecurityInfo.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, pointer, pointer, pointer, pointer]
    for symbol in ("GetSecurityInfo", "SetEntriesInAclW", "SetSecurityInfo"):
        getattr(advapi, symbol).restype = wintypes.DWORD

    sid_pointer, old_acl, descriptor, new_acl = (pointer() for _ in range(4))
    own = kernel.GetCurrentProcess()
    try:
        if not advapi.ConvertStringSidToSidW(sid, ctypes.byref(sid_pointer)):
            raise ctypes.WinError(ctypes.get_last_error())
        error = advapi.GetSecurityInfo(own, 6, 4, None, None, ctypes.byref(old_acl), None, ctypes.byref(descriptor))
        if error or not old_acl:
            raise ctypes.WinError(error or 87)
        entry = Entry(0x101000, 1, 0, Trustee(None, 0, 0, 0, sid_pointer))
        error = advapi.SetEntriesInAclW(1, ctypes.byref(entry), old_acl, ctypes.byref(new_acl))
        if error:
            raise ctypes.WinError(error)
        error = advapi.SetSecurityInfo(own, 6, 4, None, None, new_acl, None)
        if error:
            raise ctypes.WinError(error)
    finally:
        for value in (sid_pointer, descriptor, new_acl):
            if value:
                kernel.LocalFree(value)


def replica_root():
    return HOME / "observer" / "replica"


@contextmanager
def node_worker(role, *args):
    node=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
    pinned(node,NODE_SHA)
    command={
        "issuer":[node,HOME/"firma-chiusura.cjs",sys.executable,*args],
        "permit-client":[node,HOME/"ricevi-mandati.cjs"],
    }.get(role,[node,HOME/"firma-finestra.cjs",role,sys.executable])
    child=subprocess.Popen(command,stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        yield child
    finally:
        if child.stdin:
            child.stdin.close()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=5)


def send_line(child,row):
    child.stdin.write(canonical(row)+b"\n")
    child.stdin.flush()


def service_lease(read,binding):
    result=read()
    return {**result["node"],"originalParentFiletime":binding["scope"]["originalParentFiletime"]}


def offer_permit(endpoint, request, packet, ready, *, service_sid, operator_sid, verify_peer, read_lease):
    from broker_mandati import need,serve,transact_server
    with serve(endpoint,service_sid=service_sid,operator_sid=operator_sid) as pipe:
        ready()

        def respond(raw,pid):
            need(verify_peer(pid) and raw==canonical(request),"DECAM_PIPE_MANDATE_REQUEST")
            read_lease()
            return canonical(packet)

        transact_server(pipe,expected_client=verify_peer,respond=respond,seconds=8,accept_seconds=12)
        read_lease()
    return sha256(canonical(packet)).hexdigest()


def receive_permit(endpoint, action, client, *, broker_pid, verify_peer, read_lease):
    from base64 import b64encode
    from broker_mandati import need,transact_client
    request=read_line(client)["request"]
    need(request["action"]==action,"DECAM_PIPE_CLIENT_ACTION")
    accepted=None

    def verify_reply(raw):
        nonlocal accepted
        need(verify_peer(broker_pid),"DECAM_PIPE_MANDATE_SERVER")
        send_line(client,{"packet":b64encode(raw).decode("ascii"),"lease":read_lease()})
        if read_line(client)!={"verified":True}:
            return False
        accepted=raw
        return verify_peer(broker_pid)

    acknowledged=transact_client(endpoint,canonical(request),expected_server=broker_pid,verify_reply=verify_reply)
    send_line(client,{"acknowledged":acknowledged,"lease":read_lease()})
    digest=sha256(accepted).hexdigest()
    need(read_line(client)=={"packetSha256":digest},"DECAM_PIPE_CLIENT_PACKET_DRIFT")
    return json.loads(accepted),digest


def held_exit(process):
    api=process.api
    api.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    api.GetExitCodeProcess.restype=wintypes.BOOL
    code=wintypes.DWORD()
    if api.WaitForSingleObject(process.handle,5000)!=0 or not api.GetExitCodeProcess(process.handle,ctypes.byref(code)):
        raise ValueError("DECAM_SCM_EXIT_HANDLE_UNCONFIRMED")
    return code.value


def release_record(state, grant):
    from broker_pipe import need
    reservation=grant["reservation"]
    acquired=(state/(reservation+"-acquired.json")).read_bytes()
    original=(state/(reservation+"-original.json")).read_bytes()
    receipt=(state/(reservation+"-released.json")).read_bytes()
    row=json.loads(receipt)
    expected=json.loads(acquired)
    released=row.pop("releasedUTC")
    code=row.pop("parentExitCode")
    from datetime import datetime
    need(datetime.fromisoformat(released).utcoffset() is not None and code==0 and row==expected and
         sha256(acquired).hexdigest()==grant["activeSha256"] and
         sha256(original).hexdigest()==grant["originalSha256"] and not (state/"active.json").exists(),
         "DECAM_SCM_RELEASE_RECEIPT")
    return {"reservation":reservation,"parentExitCode":code,"receiptSha256":sha256(receipt).hexdigest(),
            "acquiredSha256":sha256(acquired).hexdigest(),"originalSha256":sha256(original).hexdigest()}


def close_window(ticket, proof, mandate, process):
    from broker_pipe import need
    from time import time_ns
    packet=mandate["closePacket"]
    need(proof["verified"] and sha256(canonical(packet)).hexdigest()==proof["mandateSha256"],
         "DECAM_SCM_CLOSE_PACKET_DRIFT")
    user=ctypes.WinDLL("user32",use_last_error=True)
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.IsWindow.argtypes=[wintypes.HWND]
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    gui_pid=wintypes.DWORD()
    with process(ticket["pid"]) as original:
        identity=original.observe()
        hwnd=ticket["hwnd"]
        need(user.GetWindowThreadProcessId(hwnd,ctypes.byref(gui_pid)) and gui_pid.value==ticket["pid"] and
             identity["session"]==ticket["session"] and identity["creationFiletime"]==ticket["creationFiletime"] and
             frame_valid(ticket) and time_ns()//1000000<packet["body"]["expiresAtMs"],"DECAM_SCM_CLOSE_LIVE_IDENTITY")
        need(user.PostMessageW(hwnd,0x10,0,0),"DECAM_SCM_CLOSE_POST")
        need(held_exit(original)==0,"DECAM_SCM_GUI_EXIT")
        return not user.IsWindow(hwnd)


def frame_valid(ticket):
    frame=(HOME/"observer"/"frame.png").read_bytes()
    return (len(frame)<1024*1024 and frame.startswith(b"\x89PNG\r\n\x1a\n")
            and sha256(frame).hexdigest()==ticket["frameSha256"])


def read_line(child):
    results = Queue(maxsize=1)
    Thread(target=lambda:results.put(child.stdout.readline(16384)),daemon=True).start()
    raw = results.get(timeout=7)
    if not raw.endswith(b"\n"):
        raise ValueError("DECAM_LIVE_FIXTURE_FRAME")
    return json.loads(raw)


@contextmanager
def witness_children(nonce, observer_sid, own, service_sid):
    sys.path.insert(0, str(HOME))
    from osserva import OPERATION, digest, r4, reads

    children = []
    def launch(role):
        child = subprocess.Popen([sys.executable,"-I","-S","-B",__file__,role,nonce,observer_sid],
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=None,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        children.append(child)
        return child

    try:
        guardian = launch("replica-guardian")
        ready = read_line(guardian)
        parent = launch("replica-parent")
        process = read_line(parent)
        if ready["status"] != "LEASE_READY" or process["pid"] != parent.pid:
            raise ValueError("DECAM_LIVE_FIXTURE_ORIGINAL_SCOPE")
        command = {"command":"BIND_ORIGINAL","pid":process["pid"],"creationFiletime":process["creationFiletime"]}
        guardian.stdin.write(canonical(command)+b"\n")
        guardian.stdin.flush()
        ack = read_line(guardian)
        state = replica_root()
        active, acquired, original = reads.read_records(state, guardian.pid)
        if active[0] != acquired[0] or ack["callerPid"] != own["pid"]:
            raise ValueError("DECAM_LIVE_FIXTURE_RECORD")
        scope = {"operation":OPERATION,"reservation":ready["reservation"],"request":"replica-"+nonce,
                 "session":own["session"],"originalParentPid":parent.pid,
                 "originalParentFiletime":process["creationFiletime"]}
        grant = {"operation":OPERATION,"reservation":ready["reservation"],"milestone":"BKL-046",
                 "guardianPid":guardian.pid,"currentSha256":CANONICAL["CURRENT.json"],
                 "r4ManifestSha256":CANONICAL["MANIFEST-R4.json"],"activeSha256":digest(acquired[0]),
                 "originalSha256":digest(original[0])}
        publish(HOME/"observer"/"binding.json", {"scope":scope,"ack":ack,"grant":grant,"guardian_pid":guardian.pid,
                "caller_pid":own["pid"],"caller_filetime":own["creationFiletime"]})
        yield parent,guardian
    finally:
        for child in reversed(children):
            if child.stdin:
                child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


def work(role, nonce, observer_sid, service):
    sys.path.insert(0, str(HOME))
    from broker_pipe import address, need, serve, transact_client, transact_server
    from broker_mandati import address as permit_address

    identity = {"__file__": str(HOME / "identita.py")}
    exec(compile(pinned(HOME / "identita.py", IDENTITY_SHA), "identita.py", "exec"), identity)
    process, image_digest = identity["LiveProcess"], identity["image_digest"]
    service_sid = "S-1-5-80-" + "-".join(map(str, struct.unpack("<5I", sha1(service.upper().encode("utf-16le")).digest())))
    actual_sid = user_sid()
    endpoint = address + "-" + nonce

    def checked(handle, expected, session):
        need(handle.observe() == expected and expected["session"] == session and
             image_digest(Path(expected["exe"])) == PYTHON_SHA, "DECAM_SCM_QUAL_PROCESS")
        return True

    def same_live(handle, expected, pid):
        return pid == expected["pid"] and handle.observe() == expected

    with process(os.getpid()) as me:
        own = me.observe()
        if role == "service":
            need(own["session"] == 0 and restricted() and actual_sid == service_sid, "DECAM_SCM_QUAL_SERVICE_TOKEN")
            before = canonical_readback()
            allow_peer_query(observer_sid)
            publish(HOME / "service" / "identity.json", own)
            peer = receive(HOME / "observer" / "identity.json")
            with process(peer["pid"]) as observer:
                checked(observer, peer, peer["session"])
                need(peer["session"] > 0, "DECAM_SCM_QUAL_OBSERVER_SESSION")
                from osserva import _observe_existing
                binding = receive(HOME/"observer"/"binding.json")
                need(binding["caller_pid"] == peer["pid"] and binding["caller_filetime"] == peer["creationFiletime"],
                     "DECAM_LIVE_CALLER_SCOPE")
                state = replica_root()
                binding["parent_pid"] = binding["scope"]["originalParentPid"]
                bad = {**binding,"caller_filetime":"1"}
                try:
                    with _observe_existing(state,**bad):
                        raise AssertionError("Wrong caller FILETIME was accepted")
                except ValueError as exc:
                    need(str(exc) == "DECAM_R4_CALLER_FILETIME", "DECAM_LIVE_CALLER_REFUSAL")
                with _observe_existing(state,**binding) as observe:
                    first = observe()
                    window=receive(HOME/"observer"/"window.json")
                    ticket=window["ticket"]
                    from osserva import r4
                    with process(ticket["pid"]) as graphical, node_worker("service") as verifier:
                        seen=graphical.observe()
                        need(frame_valid(ticket) and seen["creationFiletime"]==ticket["creationFiletime"]
                             and seen["session"]==ticket["session"]==peer["session"]
                             and r4.toolhelp()[ticket["pid"]][1]==binding["parent_pid"]
                             and ticket["imageSha256"]==PYTHON_SHA and image_digest(Path(seen["exe"]))==PYTHON_SHA,
                             "DECAM_SCM_WINDOW_IDENTITY")
                        send_line(verifier, {**window,"lease":service_lease(observe,binding)})
                        packet=read_line(verifier)["challenge"]
                        signed=None

                        def verify_window(raw):
                            nonlocal signed
                            need(frame_valid(ticket) and graphical.observe()==seen,"DECAM_SCM_WINDOW_DRIFT")
                            from base64 import b64encode
                            send_line(verifier,{"packet":b64encode(raw).decode("ascii"),
                                                "lease":service_lease(observe,binding)})
                            signed=read_line(verifier)
                            return signed.get("proofVerified") is True

                        need(transact_client(endpoint,canonical(packet),expected_server=peer["pid"],verify_reply=verify_window),
                             "DECAM_SCM_WINDOW_ACK")
                    second = observe()
                    need(first == second, "DECAM_LIVE_BINDING_DRIFT")
                    with process(ticket["pid"]) as graphical, process(binding["parent_pid"]) as parent_handle, \
                            node_worker("issuer",service_sid,nonce,observer_sid,ticket["bindingSha256"]) as issuer:
                        need(graphical.observe()==seen and
                             parent_handle.observe()["creationFiletime"]==binding["scope"]["originalParentFiletime"],
                             "DECAM_SCM_CLOSE_HANDLE_DRIFT")
                        send_line(issuer,{**window,"windowProof":signed})
                        configuration=read_line(issuer)
                        permit_endpoint=permit_address+"-"+configuration["claim"]["sessionNonce"]
                        start_packet=configuration.pop("startPacket")
                        start_ack=offer_permit(permit_endpoint,configuration["start"],start_packet,
                            lambda:publish(HOME/"service"/"permit-config.json",configuration),
                            service_sid=service_sid,operator_sid=observer_sid,
                            verify_peer=lambda pid:same_live(observer,peer,pid),read_lease=observe)
                        send_line(issuer,{"startAck":start_ack})
                        mandate=read_line(issuer)
                        need(observe()==first and mandate["windowProofSha256"]==signed["packetSha256"] and
                             mandate["closePacket"]["body"]["reservation"]==ticket["reservation"],
                             "DECAM_SCM_CLOSE_LEASE_DRIFT")
                        close_packet=mandate.pop("closePacket")
                        close_ack=offer_permit(permit_endpoint,configuration["close"],close_packet,
                            lambda:publish(HOME/"service"/"mandate.json",mandate),
                            service_sid=service_sid,operator_sid=observer_sid,
                            verify_peer=lambda pid:same_live(observer,peer,pid),read_lease=observe)
                        closure=receive(HOME / "observer" / "confirmed.json")
                        need(closure["nonce"]==nonce and closure["windowGone"] and held_exit(graphical)==0 and
                             closure["mandateSha256"]==closure["closeSha256"]==close_ack and
                             closure["startSha256"]==start_ack,
                             "DECAM_SCM_QUAL_CONFIRMATION")
                        need(observe()==first,"DECAM_SCM_RELEASE_BEFORE_PARENT_EXIT")
                        exit_proof={key:ticket[key] for key in
                                    ("reservation","terminalSha256","frameSha256","pid","creationFiletime")}
                        send_line(issuer,{**exit_proof,"exitCode":0,"windowGone":True,"originalHandleVerified":True})
                        release=read_line(issuer)
                        need(release["grant"]["action"]=="RELEASE" and release["replayRejected"] and
                             release["grant"]["reservation"]==ticket["reservation"],"DECAM_SCM_RELEASE_GRANT")
                        publish(HOME/"service"/"grant.json",release["grant"])
                        need(held_exit(parent_handle)==0,"DECAM_SCM_PARENT_EXIT")
                        try:
                            observe()
                        except (ValueError,OSError) as exc:
                            need(str(exc) == "ORIGINAL_PROCESS_NOT_LIVE", "DECAM_LIVE_POST_EXIT_UNCERTAIN")
                        else:
                            raise ValueError("DECAM_LIVE_EXIT_WAS_ACCEPTED")
                        publish(HOME/"service"/"parent-exit.json",{"reservation":ticket["reservation"],"exitCode":0})
                record=receive(HOME/"observer"/"released.json")
                need(record==release_record(state,binding["grant"]),"DECAM_SCM_RELEASE_READBACK")
                after = canonical_readback()
                publish(HOME / "service" / "riscontro.json", {"session": 0, "restricted": True,
                        "serviceSidVerified": True, "observerSession": peer["session"], "kernelPeerPidVerified": True,
                        "responseVerified": True, "scope": "SCM_LIVE_R4_WINDOW_PROOF", "sameReadback": before == after,
                        "canonicalReadback": after, "liveReservationObservedTwice": True,
                        "wrongCallerFiletimeRejected": True,"staleParentRejected": True,"windowProof":signed,
                        "signedClose":closure,"signerR4Readbacks":release["r4Samples"],
                        "mandatePipe":{"acks":2,"startSha256":start_ack,"closeSha256":close_ack,
                                       "peerPidAndLiveIdentityVerified":True},
                        "release":{"parentHandleExitCode":0,"releaseReplayRejected":True,"record":record}})
        else:
            need(own["session"] > 0 and actual_sid == observer_sid, "DECAM_SCM_QUAL_OBSERVER_TOKEN")
            allow_peer_query(service_sid)
            peer = receive(HOME / "service" / "identity.json")
            with process(peer["pid"]) as service_handle, witness_children(nonce,observer_sid,own,service_sid) as children, \
                    node_worker("observer") as observer_signer, node_worker("permit-client") as permit_client:
                parent,guardian=children
                checked(service_handle, peer, 0)
                send_line(parent,{"command":"WINDOW"})
                facts=read_line(parent)
                binding=receive(HOME/"observer"/"binding.json")
                need(facts["parentPid"]==parent.pid and frame_valid(facts),"DECAM_SCM_ORIGINAL_WINDOW")
                from osserva import _observe_existing
                from base64 import b64decode
                ticket={**{key:facts[key] for key in ("pid","hwnd","session","creationFiletime","frameSha256")},
                        "operation":binding["scope"]["operation"],"reservation":binding["scope"]["reservation"],
                        "originalParentPid":parent.pid,"imageSha256":PYTHON_SHA,"request":binding["scope"]["request"],
                        "nonce":nonce,"bindingSha256":sha256(canonical(binding)).hexdigest(),
                        "terminalSha256":sha256(canonical(facts)).hexdigest()}
                subject=sha256(b"DECam session zero window fixture").hexdigest()
                public=read_line(observer_signer)
                window={**public,"ticket":ticket,"subjectSha256":subject}
                with _observe_existing(replica_root(),**binding,parent_pid=parent.pid) as observe, \
                        serve(endpoint, observer_sid=observer_sid, service_sid=service_sid) as server:
                    publish(HOME/"observer"/"window.json",window)
                    publish(HOME/"observer"/"identity.json",own)

                    def respond(raw, pid):
                        value = json.loads(raw)
                        need(raw == canonical(value) and same_live(service_handle, peer, pid),
                             "DECAM_SCM_QUAL_CHALLENGE")
                        send_line(observer_signer,{"challenge":value,"subjectSha256":subject,"ticket":ticket,
                                                  "lease":service_lease(observe,binding)})
                        return b64decode(read_line(observer_signer)["packet"],validate=True)

                    transact_server(server, expected_client=lambda pid: same_live(service_handle, peer, pid),
                                    respond=respond, accept_seconds=12, seconds=5)
                    configuration=receive(HOME/"service"/"permit-config.json",max_bytes=12288)
                    permit_endpoint=permit_address+"-"+configuration["claim"]["sessionNonce"]
                    client_scope={**binding["scope"],"descriptorSha256":configuration["close"]["descriptorSha256"],
                                  "nonce":ticket["nonce"]}
                    read_lease=lambda:service_lease(observe,binding)
                    send_line(permit_client,{**configuration,"scope":client_scope,"lease":read_lease()})
                    peer_live=lambda pid:same_live(service_handle,peer,pid)
                    _,start_ack=receive_permit(permit_endpoint,"START_NATIVE",permit_client,broker_pid=peer["pid"],
                                               verify_peer=peer_live,read_lease=read_lease)
                    mandate=receive(HOME/"service"/"mandate.json")
                    packet,close_ack=receive_permit(permit_endpoint,"CLOSE_NATURAL",permit_client,broker_pid=peer["pid"],
                                                   verify_peer=peer_live,read_lease=read_lease)
                    mandate["closePacket"]=packet
                    send_line(observer_signer,{"mandate":mandate,"lease":service_lease(observe,binding)})
                    proof=read_line(observer_signer)
                    service_lease(observe,binding)
                    window_gone=close_window(ticket,proof,mandate,process)
                need(window_gone,"DECAM_LIVE_ORIGINAL_EXIT")
                publish(HOME / "observer" / "confirmed.json", {**proof,"nonce":nonce,"windowGone":True,
                        "startSha256":start_ack,"closeSha256":close_ack})
                grant=receive(HOME/"service"/"grant.json")
                scope={"reservation":ticket["reservation"],"exitCode":0}
                need(grant["action"]=="RELEASE" and grant["reservation"]==scope["reservation"] and
                     re.fullmatch("[a-f0-9]{64}",grant["claimSha256"]),"DECAM_SCM_RELEASE_GRANT")
                send_line(parent,{"command":"FINISH"})
                need(parent.wait(timeout=5)==0 and receive(HOME/"service"/"parent-exit.json")==scope,
                     "DECAM_SCM_PARENT_EXIT")
                state=replica_root()
                need((state/"active.json").is_file() and not (state/(scope["reservation"]+"-released.json")).exists(),
                     "DECAM_SCM_RELEASE_PRECONDITION")
                send_line(guardian,{"command":"RELEASE"})
                need(read_line(guardian)=={"status":"LEASE_RELEASED"} and guardian.wait(timeout=5)==0,
                     "DECAM_SCM_RELEASE_ACK")
                publish(HOME/"observer"/"released.json",release_record(state,binding["grant"]))
                need(receive(HOME/"service"/"riscontro.json")["staleParentRejected"] is True,
                     "DECAM_LIVE_SERVICE_END")


def main(role, nonce, observer_sid, binding_pin=None):
    service = "DSGDecamWindowQual" + nonce
    if (role not in {"observer", "service", "replica-guardian", "replica-parent", "read-live"} or not re.fullmatch("[a-f0-9]{32}", nonce)
            or not re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", observer_sid)
            or HOME.name != "DSG-DECam-R4-Window-Qualification-" + nonce
            or HOME.parent != Path(os.environ["ProgramData"])
            or os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED"):
        raise ValueError("DECAM_SCM_QUAL_SCOPE")
    if role=="read-live":
        sys.path.insert(0,str(HOME))
        from broker_pipe import need
        from osserva import _observe_existing,session_of
        expected="S-1-5-80-"+"-".join(map(str,struct.unpack("<5I",sha1(service.upper().encode("utf-16le")).digest())))
        need(binding_pin and re.fullmatch("[a-f0-9]{64}",binding_pin) and restricted() and
             user_sid()==expected and session_of(os.getpid())==0,"DECAM_SCM_LIVE_READ_SCOPE")
        binding=json.loads(pinned(HOME/"observer"/"binding.json",binding_pin))
        with _observe_existing(replica_root(),**binding,parent_pid=binding["scope"]["originalParentPid"]) as read:
            print(json.dumps(read()["node"]))
        return
    if role == "observer":
        work(role, nonce, observer_sid, service)
        return
    if role in {"replica-guardian","replica-parent"}:
        sys.path.insert(0, str(HOME))
        from osserva import OPERATION, r4, reads, session_of
        service_sid = "S-1-5-80-" + "-".join(map(str, struct.unpack("<5I", sha1(service.upper().encode("utf-16le")).digest())))
        allow_peer_query(service_sid)
        if role=="replica-guardian":
            raise SystemExit(r4.serve("BKL-046",OPERATION,state=replica_root()))
        inspectors=reads.ProcessObservers(r4.toolhelp)
        pid=os.getpid()
        with inspectors.open(pid) as handle:
            row=inspectors.sample({pid:handle})[pid]
        print(json.dumps({"pid":pid,"session":session_of(pid),"creationFiletime":str(row["creationFiletime"])}),
              flush=True)
        request = json.loads(sys.stdin.buffer.readline(4096))
        if request!={"command":"WINDOW"}:
            raise ValueError("DECAM_SCM_WINDOW_COMMAND")
        window=subprocess.Popen([sys.executable,"-I","-S","-B",HOME/"grafica.py",HOME/"observer",service_sid],
                                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            print(json.dumps(read_line(window)),flush=True)
            if window.wait(timeout=45)!=0:
                raise ValueError("DECAM_SCM_WINDOW_EXIT")
        finally:
            if window.poll() is None:
                window.kill()
                window.wait(timeout=5)
        finish=sys.stdin.buffer.readline(4096)
        raise SystemExit(0 if finish==b'{"command":"FINISH"}\n' else 37)
    scope = {"__file__": str(SCM)}
    exec(compile(pinned(SCM, SCM_SHA), str(SCM), "exec"), scope)
    scope["NAME"] = service

    def prepare():
        def workload(stop):
            try:
                work(role, nonce, observer_sid, service)
            except Exception as exc:
                publish(HOME / "service" / "errore.json", {"errorClass": type(exc).__name__, "detail": str(exc)})
                raise
            finally:
                stop.set()
        return workload

    raise SystemExit(scope["dispatch"](prepare))


if __name__ == "__main__":
    main(*sys.argv[1:])
