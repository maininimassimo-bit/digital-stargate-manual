"""Verify exclusive publication against real Windows witnesses and the existing Node reader."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from contextlib import ExitStack
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parent


def load_bytes(row):
    path = ROOT / row["path"]
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == row["sha256"], path
    return path, raw


def load(row, name):
    path, raw = load_bytes(row)
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def exercise(directory, scenario, modules, fixture, node):
    state = directory / scenario
    state.mkdir()
    folder = ROOT / ("fixture-" + directory.name + "-" + scenario)
    folder.mkdir()
    (folder / "output").mkdir()
    nonce = secrets.token_hex(32)
    guard = modules["guardian"]
    r4_base = Path(modules["r4"].__file__).parent
    with ExitStack() as cleanup:
        lease = guard.start([ROOT / "guardian.py", "--guardian", r4_base, state])
        cleanup.callback(guard.cleanup, lease)
        events = guard.ready(lease.stdout)
        reserved = guard.receive(events, "LEASE_READY")["reservation"]
        child = subprocess.Popen([sys.executable, "-I", "-B", "-S", str(fixture), str(folder), node, nonce],
                                 stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        cleanup.callback(guard.cleanup, child)
        cleanup.callback(lambda: (folder / "close").touch() if child.poll() is None else None)
        birth = guard.born(child)
        guard.send(lease, dict(command="BIND_ORIGINAL", pid=child.pid, creationFiletime=birth))
        bound = guard.receive(events, "ORIGINAL_BOUND")
        leaf = folder / "helper-ready.json"
        deadline = time.monotonic() + 8
        ready = folder / "ready.json"
        while not ready.exists() or not ready.read_bytes():
            assert child.poll() is None and time.monotonic() < deadline
            time.sleep(0.02)
        marker = json.loads(ready.read_bytes())
        peer = marker["pid"]
        assert not leaf.exists()
        collector = modules["collector"]
        watcher = collector.ProcessObservers(modules["r4"].toolhelp)
        peer_pin = cleanup.enter_context(watcher.open(peer))
        facts = watcher.sample({peer: peer_pin})[peer]
        records = collector.read_records(state, lease.pid)
        generation = sha256(records[0][0] + records[2][0]).hexdigest()
        expected = dict(operation="CENTERED_DRIZZLE_OS_WITNESS_ONLY", reservation=reserved,
                        operatorPid=bound["callerPid"], guardianPid=lease.pid, pid=child.pid,
                        creationFiletime=birth, peerPid=peer, peerCreationFiletime=marker["creationFiletime"])
        identity = modules["native_identity"]
        api = identity._api()
        verify, attach_helper, verify_after_exit = cleanup.enter_context(modules["preboot"].observe(
            state, expected, watcher, collector.read_records, lambda handle: identity.handle_facts(api, handle)))
        observer = SimpleNamespace(_facts=lambda: identity.handle_facts(api, peer_pin))
        window = modules["window_actions"].OwnedWindow(observer)
        assert window.identity["pid"] == peer and window.identity["creationFiletime"] == str(facts["creationFiletime"])
        binding = dict(reservation=reserved, pid=peer, creationFiletime=str(facts["creationFiletime"]),
                       descriptorSha256="b" * 64, bindingSha256="c" * 64)
        endpoint, endpoint_bytes = load_bytes(modules["spec"]["pins"]["endpoint"])
        entry = folder / "endpoint.cjs"
        entry.write_bytes(endpoint_bytes)
        endpoint_config = {}
        for key in ("announce", "handoff", "channel", "transport"):
            pathname, payload = load_bytes(modules["spec"]["pins"][key])
            endpoint_config[key + "Path"] = str(pathname)
            endpoint_config[key + "Pin"] = sha256(payload).hexdigest()
        (folder / "endpoint-config.json").write_text(json.dumps(endpoint_config), encoding="utf-8")
        code_pin = sha256(entry.read_bytes()).hexdigest()
        launch = dict(launchNonce=nonce, generation=generation, helperSha256=code_pin, binding=binding)
        active, _, original_record = (item[0] for item in records)
        r4_binding = dict(expected, activeSha256=sha256(active).hexdigest(),
                          originalSha256=sha256(original_record).hexdigest())
        spec = modules["spec"]
        def build_context(scoped, helper):
            return dict(binding=dict(scoped, peerPid=peer, **helper), authorityBinding=r4_binding,
                        exe=sys.executable, server=str(ROOT / "authority.py"),
                        coordinator=modules["r4"].__file__,
                        helpers=str(Path(modules["collector"].__file__).parent), witness=str(entry), state=str(state))

        def publish_for_pid(requested_pid):
            assert requested_pid == pid
            assert attach_helper(pid, r4_binding["helperCreationFiletime"]) == generation
            return modules["supervisore"].publish_handoff(
                folder, dict(launch, helperPid=requested_pid), facts, build_context,
                lambda _: verify(), lambda helper, pin: sha256(entry.read_bytes()).hexdigest() == pin,
                pin_helper=modules["rendezvous"].pin_helper, observer=watcher,
                read_stable=collector.read_stable, now_ms=lambda: time.time_ns() // 1_000_000)

        context = dict(reservation=reserved, childPid=peer, childCreationFiletime=binding["creationFiletime"],
                       descriptorSha256=binding["descriptorSha256"], bindingSha256=binding["bindingSha256"])
        boot = dict(schema="BKL046_PIPE_LAYOUT_SMOKE_V2", build=1719, context=context, pipeBinding=binding,
                    helper=dict(exe=node, entry=str(entry), handoff=str(folder / "handoff.json")),
                    launchNonce=nonce, expectedGeneration=generation, helperSha256=code_pin)
        mailbox = modules["mailbox"].SupervisorMailbox(
            folder, boot, verify, publish_for_pid, collector.read_stable)
        assert not mailbox.serve_next()

        def exchange(index, action, payload, sent_nonce=nonce):
            raw = json.dumps(dict(sequence=index, action=action, payload=payload, launchNonce=sent_nonce,
                                  descriptorSha256=context["descriptorSha256"])).encode()
            (folder / f"supervisor-{index}-request.json").write_bytes(raw)
            assert mailbox.serve_next()
            reply = json.loads((folder / f"supervisor-{index}-response.json").read_bytes())
            assert reply["sequence"] == index and reply["requestSha256"] == sha256(raw).hexdigest()
            assert reply["ok"] is True
            return reply["value"]

        if scenario == "stale-mailbox":
            try:
                exchange(1, "boot", {}, "0" * 64)
            except ValueError as error:
                assert str(error) == "supervisor request belongs to another launch"
            else:
                raise AssertionError("foreign launch accepted")
            assert mailbox.failed and not (folder / "supervisor-1-response.json").exists()
            assert not (folder / "handoff.json").exists()
            (folder / "close").touch()
            assert child.wait(timeout=8) == 0
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
            return dict(mailboxAccepted=False, handoffVerified=False, storageWritten=False, captured=False, closed=False,
                        isolatedRelease=False, isolatedRetained=True, refusal="supervisor request belongs to another launch")

        assert exchange(1, "boot", {}) == boot
        assert exchange(2, "verify-process", {"context":context}) is True
        assert not leaf.exists() and not (folder / "start-helper").exists()
        (folder / "start-helper").touch()
        deadline = time.monotonic() + 8
        while not leaf.exists() or (folder / "helper-ready.tmp").exists():
            assert child.poll() is None and time.monotonic() < deadline
            time.sleep(0.02)
        announcement = json.loads(leaf.read_bytes())
        assert announcement["parentPid"] == peer
        pid = announcement["pid"]
        with watcher.open(pid) as probe:
            helper = watcher.sample({pid:probe})[pid]
        r4_binding.update(helperPid=pid, helperCreationFiletime=str(helper["creationFiletime"]))
        handoff = exchange(3, "helper-handoff",
                           dict(context=context, pid=pid, helperSha256=code_pin, nonce=nonce))
        assert exchange(4, "verify-process", {"context":context}) is True

        def write_record(filename, row):
            data = (json.dumps(row, sort_keys=True) + "\n").encode()
            with (folder / filename).open("xb") as stream:
                stream.write(data)
            return sha256(data).hexdigest()

        def wait_for(name):
            leaf = folder / name
            deadline = time.monotonic() + 8
            while not leaf.exists() or not leaf.read_bytes():
                assert child.poll() is None and time.monotonic() < deadline, name
                time.sleep(0.02)
            return json.loads(leaf.read_bytes())

        def request_frame(sequence, action, **fields):
            write_record(f"pipe-{sequence}-tx.json", dict(seq=sequence, action=action, **fields))

        def receive_frame(sequence):
            reply = wait_for(f"pipe-{sequence}-rx.json")
            assert reply.get("ok") is True and reply.get("seq") == sequence
            return reply

        request_frame(0, "bootstrap", directory=folder.as_posix(),
                      proof=dict(file=(folder/"handoff.json").as_posix(), sha256=handoff["sha256"]))
        assert receive_frame(0)["authorityGeneration"] == generation
        request_frame(1, "open", args=binding)
        assert receive_frame(1)["authorityGeneration"] == generation
        if scenario == "changed-before-put":
            path = state / (reserved + "-original.json")
            path.write_bytes(path.read_bytes() + b" ")
        layout = bytes.fromhex("0000803f000000800000003e")
        layout_pin = sha256(layout).hexdigest()
        request_frame(2, "put", args=dict(leaf="layout.f32le", sha256=layout_pin,
                                          base64="AACAPwAAAIAAAAA+"))
        if scenario != "changed-before-put":
            assert receive_frame(2)["sha256"] == layout_pin
            request_frame(3, "read", args=dict(leaf="layout.f32le"))
            assert receive_frame(3)["sha256"] == layout_pin
            (folder / "pipe-eof").touch()
        helper_exit = wait_for("helper-exit.json")
        if scenario == "changed-before-put":
            denial = dict(reason=helper_exit["error"])
            assert helper_exit["code"] == 37
            assert denial == {"reason":"registry bytes changed"}
            assert not list((folder / "output").iterdir())
            assert not (folder / "capture.bmp").exists() and not (folder / "wm-close.json").exists()
            (folder / "close").touch()
            assert child.wait(timeout=8) == 0
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
            return dict(mailboxAccepted=True, handoffVerified=True, storageWritten=False, captured=False, closed=False,
                        isolatedRelease=False, isolatedRetained=True, refusal=denial["reason"])
        assert verify_after_exit() == generation
        assert helper_exit == {"code":0,"error":""}
        helper_terminal = {"layoutSha256":layout_pin}
        term = modules["terminale"]
        terminal_binding = {key: handoff[key] for key in (
            "reservation", "descriptorSha256", "helperPid", "helperCreationFiletime", "generation", "helperReadySha256",
        )}
        terminal_binding.update(bindingSha256=binding["bindingSha256"], childPid=peer,
                                childCreationFiletime=binding["creationFiletime"], handoffSha256=handoff["sha256"])
        terminal = dict(terminal_binding, schema="BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2",
                        layout=dict(bytes=12, sha256=helper_terminal["layoutSha256"]), helperExitCode=0,
                        drizzleIntegrationCalls=0, scientificAcceptance=False, releaseAuthorized=False)
        receipt_pin = write_record("terminal.json", terminal)
        if scenario == "changed-claim":
            claim = folder / "handoff.claim.json"
            body = json.loads(claim.read_bytes())
            body["helperPid"] += 1
            claim.write_text(json.dumps(body), encoding="utf-8")
        failure = None
        try:
            term.capture_then_close(folder, terminal_binding, receipt_pin, collector.read_stable,
                                    verify_after_exit, window)
        except ValueError as error:
            failure = str(error)
        if scenario == "success":
            assert failure is None and child.wait(timeout=8) == 0
            assert json.loads((folder / "wm-close.json").read_bytes()) == {"hwnd":window.identity["hwnd"]}
            assert identity.handle_facts(api, peer_pin)["exitCode"] == 0
            guard.send(lease, dict(command="RELEASE"))
            guard.receive(events, "LEASE_RELEASED")
            assert lease.wait(timeout=8) == 0 and not (state / "active.json").exists()
        else:
            assert failure == "helper claim binding differs"
            assert not (folder / "capture.bmp").exists() and not (folder / "wm-close.json").exists()
            assert child.poll() is None
            (folder / "close").touch()
            assert child.wait(timeout=8) == 0
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
        return dict(mailboxAccepted=True, handoffVerified=True, helperZeroExitVerified=True, refusal=failure, storageWritten=True,
                    captured=(folder / "capture.bmp").exists(), closed=(folder / "wm-close.json").exists(),
                    isolatedRelease=scenario == "success", isolatedRetained=scenario != "success")


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {name: load(spec["pins"][name], name)
               for name in ("binding", "collector", "r4", "native_identity", "preboot", "guardian", "supervisore", "rendezvous", "window_identity", "window_actions", "terminale", "mailbox")}
    modules["spec"] = spec
    fixture, _ = load_bytes(spec["pins"]["fixture"])
    load_bytes(spec["pins"]["announce"])
    load_bytes(spec["pins"]["originalFixture"])
    directory = Path(sys.argv[1])
    assert directory.resolve().parent == ROOT and directory.name in {"prova", "replay"}
    directory.mkdir()
    rows = {name: exercise(directory, name, modules, fixture, sys.argv[2])
            for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_STDIO_ENDPOINT_R4_ISOLATED_V1", scenarios=rows,
                  windowsIdentityObserved=True, terminalReceiptSynthetic=True, actualLayoutTransport=True, liveEndpointAuthority=True, liveMailboxAuthority=True, bootBeforeHelper=True, realEndpointStdio=True, actualR4Authority=True, canonicalRegistryAccessed=False,
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    raw = (json.dumps(report, sort_keys=True) + "\n").encode()
    (directory / "riepilogo.json").write_bytes(raw)
    print(raw.decode(), end="")


if __name__ == "__main__":
    main()
