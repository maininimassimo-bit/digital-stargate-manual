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
    folder = Path("O:/") / ("BKL046-Drizzle-pipe-smoke-fixture-" + secrets.token_hex(10))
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

        handoff = None
        helper_probe = None

        def publish_for_pid(requested_pid):
            nonlocal handoff, helper_probe
            assert not (folder / "helper-ready.tmp").exists()
            announcement = json.loads(collector.read_stable(leaf, limit=1024)[0])
            assert requested_pid == announcement["pid"] and announcement["parentPid"] == peer
            pid = requested_pid
            helper_probe = cleanup.enter_context(watcher.open(pid))
            helper = watcher.sample({pid:helper_probe})[pid]
            r4_binding.update(helperPid=pid, helperCreationFiletime=str(helper["creationFiletime"]))
            assert requested_pid == pid
            assert attach_helper(pid, r4_binding["helperCreationFiletime"]) == generation
            handoff = modules["supervisore"].publish_handoff(
                folder, dict(launch, helperPid=requested_pid), facts, build_context,
                lambda _: verify(), lambda helper, pin: sha256(entry.read_bytes()).hexdigest() == pin,
                pin_helper=modules["rendezvous"].pin_helper, observer=watcher,
                read_stable=collector.read_stable, now_ms=lambda: time.time_ns() // 1_000_000)

            return handoff

        def verify_current_phase():
            if helper_probe is not None and identity.handle_facts(api, helper_probe)["exited"]:
                return verify_after_exit()
            return verify()

        context = dict(reservation=reserved, childPid=peer, childCreationFiletime=binding["creationFiletime"],
                       descriptorSha256=binding["descriptorSha256"], bindingSha256=binding["bindingSha256"])
        boot = dict(schema="BKL046_PIPE_LAYOUT_SMOKE_V2", build=1719, context=context, pipeBinding=binding,
                    helper=dict(exe=Path(node).as_posix(), entry=entry.as_posix(), handoff=(folder / "handoff.json").as_posix()),
                    launchNonce=nonce, expectedGeneration=generation, helperSha256=code_pin)
        mailbox = modules["mailbox"].SupervisorMailbox(
            folder, boot, verify_current_phase, publish_for_pid, collector.read_stable)
        assert not mailbox.serve_next()

        pins = {key: (row["path"], row["sha256"]) for key, row in spec["pjsrSources"].items()}
        candidate = modules["render"].render(folder.as_posix(), nonce, binding["descriptorSha256"], pins)
        (folder / "candidate.js").write_bytes(candidate)
        fixture_js, _ = load_bytes(spec["pins"]["clientFixture"])
        with (folder / "client-error.txt").open("xb") as stderr:
            client = subprocess.Popen([node, str(fixture_js), str(folder)],
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            cleanup.callback(guard.cleanup, client)
            deadline = time.monotonic() + 13
            while client.poll() is None:
                assert child.poll() is None and time.monotonic() < deadline, "candidate stalled"
                if mailbox.sequence == 1:
                    assert not leaf.exists() and not (folder / "start-helper").exists()
                mailbox.serve_next()
                time.sleep(0.015)
            assert client.returncode == 0, (folder / "client-error.txt").read_text()
        assert handoff is not None and verify_after_exit() == generation
        assert json.loads((folder/"helper-exit.json").read_bytes()) == {"code":0,"error":""}
        term = modules["terminale"]
        terminal_binding = {key: handoff[key] for key in (
            "reservation", "descriptorSha256", "helperPid", "helperCreationFiletime", "generation", "helperReadySha256",
        )}
        terminal_binding.update(bindingSha256=binding["bindingSha256"], childPid=peer,
                                childCreationFiletime=binding["creationFiletime"], handoffSha256=handoff["sha256"])
        terminal = json.loads((folder / "terminal.json").read_bytes())
        assert terminal["layout"] == {"bytes":12,"sha256":sha256(term.LAYOUT).hexdigest()}
        assert terminal["helperExitCode"] == 0
        receipt_pin = modules["terminale_console"].terminal_pin(
            (folder/"client-console.log").read_text(encoding="ascii"), folder, terminal_binding,
            verify_after_exit, collector.read_stable)
        if scenario == "changed-claim":
            claim = folder / "handoff.claim.json"
            body = json.loads(claim.read_bytes())
            body["helperPid"] += 1
            claim.write_text(json.dumps(body), encoding="utf-8")
        def review():
            return {"reviewedSubject":"fixture-exact-subject"}

        def console(owned, binding):
            if scenario == "foreign-console":
                owned["pid"] += 1
            return dict(identity=owned, reservation=binding["reservation"], descriptorSha256=binding["descriptorSha256"],
                        generation=binding["generation"], idle=scenario != "busy-console", images=0, dialogs=0,
                        unsaved=0, observedMs=time.time_ns()//1_000_000, receiptSha256=receipt_pin,
                        text=(folder/"client-console.log").read_text(encoding="ascii"))

        def peer_poll():
            value = identity.handle_facts(api, peer_pin)
            return value["exitCode"] if value["exited"] else None

        def peer_wait(timeout):
            until = time.monotonic() + timeout
            while peer_poll() is None:
                assert time.monotonic() < until
                time.sleep(0.02)
            return peer_poll()

        failure = None
        try:
            receipt = modules["sorveglia"].finish(
                SimpleNamespace(poll=peer_poll,wait=peer_wait), window, folder, terminal_binding,
                observe_console=console, authority=verify_after_exit, signed_review=review,
                read_stable=collector.read_stable, marker=modules["terminale_console"].terminal_pin,
                terminal=term.capture_then_close)
            assert receipt["childExitCode"] == 0 and receipt["window"] == window.identity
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
            assert failure == {"changed-claim":"helper claim binding differs",
                "foreign-console":"console observation belongs to another launch",
                "busy-console":"unsafe or uncertain native window state"}[scenario]
            assert not (folder / "capture.bmp").exists() and not (folder / "wm-close.json").exists()
            assert child.poll() is None
            (folder / "close").touch()
            assert child.wait(timeout=8) == 0
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
        assert (folder / "normal-exit.json").exists() == (scenario == "success")
        return dict(normalExitEvidence=scenario=="success", mailboxAccepted=True, handoffVerified=True, helperZeroExitVerified=True, refusal=failure, storageWritten=True,
                    captured=(folder / "capture.bmp").exists(), closed=(folder / "wm-close.json").exists(),
                    isolatedRelease=scenario == "success", isolatedRetained=scenario != "success")


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {name: load(spec["pins"][name], name)
               for name in ("binding", "collector", "r4", "native_identity", "preboot", "guardian", "supervisore", "rendezvous", "window_identity", "window_actions", "terminale", "mailbox", "render", "terminale_console", "sorveglia")}
    modules["spec"] = spec
    fixture, _ = load_bytes(spec["pins"]["fixture"])
    load_bytes(spec["pins"]["announce"])
    load_bytes(spec["pins"]["originalFixture"])
    directory = Path(sys.argv[1])
    assert directory.resolve().parent == ROOT and directory.name in {"prova", "replay"}
    directory.mkdir()
    rows = {name: exercise(directory, name, modules, fixture, sys.argv[2])
            for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_NATIVE_SUPERVISION_ISOLATED_V1", scenarios=rows,
                  windowsIdentityObserved=True, terminalProducedByCandidate=True, observedConsoleSimulated=True, signedReviewSimulated=True, pjsrApisSimulated=True, actualLayoutTransport=True, liveEndpointAuthority=True, liveMailboxAuthority=True, bootBeforeHelper=True, realEndpointStdio=True, actualR4Authority=True, canonicalRegistryAccessed=False,
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    raw = (json.dumps(report, sort_keys=True) + "\n").encode()
    (directory / "riepilogo.json").write_bytes(raw)
    print(raw.decode(), end="")


if __name__ == "__main__":
    main()
