"""Connect the original native process and reviewed operator to the layout supervisor."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from types import SimpleNamespace


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def wait_until_terminal(directory, process, mailbox, expected, read_stable, *, duration=40,
                        monotonic=time.monotonic, pause=time.sleep):
    """Keep servicing the original script until it has flushed its console marker."""
    deadline = monotonic() + duration
    marker = directory / "terminal-ready.json"
    while monotonic() < deadline:
        require(process.poll() is None, "original process exited before terminal evidence")
        mailbox.serve_next()
        try:
            raw, _ = read_stable(marker, limit=1024)
        except FileNotFoundError:
            pause(.015)
            continue
        row = json.loads(raw)
        receipt, _ = read_stable(directory / "terminal.json", limit=4096)
        require(row == dict(reservation=expected["reservation"],
                            descriptorSha256=expected["descriptorSha256"],
                            receiptSha256=sha256(receipt).hexdigest()), "terminal readiness does not bind receipt")
        return row["receiptSha256"]
    raise ValueError("native terminal evidence timed out")


def supervise_layout(process, directory, expected, config, *, modules, observe_lease, signed_review, observe_console):
    collector, r4, identity = (modules[key] for key in ("collector", "r4", "native_identity"))
    native = identity.OriginalHandleWitness(SimpleNamespace(child=process))
    watcher = collector.ProcessObservers(r4.toolhelp)
    api = identity._api()
    state = modules["admission"].installed_state(collector.read_stable)
    require(observe_lease().get("canonicalR4") is True, "native admission not canonical")
    active, _, original_record = (part[0] for part in collector.read_records(state, expected["guardianPid"]))
    generation = sha256(active + original_record).hexdigest()
    r4_binding = dict(operation=expected["operation"], reservation=expected["reservation"],
                      operatorPid=expected["operatorPid"], guardianPid=expected["guardianPid"],
                      pid=os.getpid(), creationFiletime=expected["parentCreationFiletime"],
                      peerPid=native.identity["pid"], peerCreationFiletime=native.identity["creationFiletime"],
                      activeSha256=sha256(active).hexdigest(), originalSha256=sha256(original_record).hexdigest())
    binding = dict(reservation=expected["reservation"], pid=native.identity["pid"],
                   creationFiletime=native.identity["creationFiletime"],
                   descriptorSha256=expected["descriptorSha256"], bindingSha256=config["bindingSha256"])
    context = dict(reservation=binding["reservation"], childPid=binding["pid"],
                   childCreationFiletime=binding["creationFiletime"], descriptorSha256=binding["descriptorSha256"],
                   bindingSha256=binding["bindingSha256"])
    entry = directory / "endpoint.cjs"
    nonce, endpoint_pin = (config[key] for key in ("launchNonce", "helperSha256"))

    with ExitStack() as owned:
        active_review = signed_review()
        verify_live, attach, after_exit = owned.enter_context(modules["preboot"].observe(
            state, r4_binding, watcher, collector.read_records, lambda handle: identity.handle_facts(api, handle)))
        helper_handle = None
        handoff = None

        def observed():
            require(observe_lease().get("canonicalR4") is True and native._facts()["exited"] is False,
                    "native authority or original process lost")
            if helper_handle is not None and identity.handle_facts(api, helper_handle)["exited"]:
                return after_exit()
            return verify_live()

        def publish(helper_pid):
            nonlocal handoff, helper_handle
            helper_handle = owned.enter_context(watcher.open(helper_pid))
            facts = watcher.sample({binding["pid"]: native._handle})[binding["pid"]]
            born = identity.handle_facts(api, helper_handle)["creationFiletime"]
            require(attach(helper_pid, born) == generation, "helper authority differs")
            r4_binding.update(helperPid=helper_pid, helperCreationFiletime=born)

            def authority_context(scoped, details):
                return dict(binding=dict(scoped, peerPid=binding["pid"], **details), authorityBinding=r4_binding,
                            exe=config["python"], server=config["authorityServer"],
                            coordinator=str(modules["admission"].ROOT / "coordinator.py"),
                            helpers=config["helpers"], witness=str(entry), state=str(state))

            handoff = modules["supervisore"].publish_handoff(
                directory, dict(launchNonce=nonce, generation=generation, helperSha256=endpoint_pin,
                                helperPid=helper_pid, binding=binding), facts, authority_context,
                lambda _: observed(), lambda _, pin: sha256(collector.read_stable(entry, limit=65536)[0]).hexdigest()==pin,
                pin_helper=modules["rendezvous"].pin_helper, observer=watcher, read_stable=collector.read_stable,
                now_ms=lambda: time.time_ns() // 1_000_000)
            return handoff

        boot = dict(schema="BKL046_PIPE_LAYOUT_SMOKE_V2", build=1719, context=context, pipeBinding=binding,
                    helper=dict(exe=Path(config["node"]).as_posix(), entry=entry.as_posix(),
                                handoff=(directory / "handoff.json").as_posix()),
                    launchNonce=nonce, expectedGeneration=generation, helperSha256=endpoint_pin)
        mailbox = modules["mailbox"].SupervisorMailbox(directory, boot, observed, publish, collector.read_stable)
        marker_pin = wait_until_terminal(directory,process,mailbox,context,collector.read_stable)
        require(handoff is not None and after_exit() == generation and signed_review() == active_review,
                "layout terminal authority missing")
        terminal_binding = dict(context, helperPid=handoff["helperPid"],
                                helperCreationFiletime=handoff["helperCreationFiletime"], generation=generation,
                                helperReadySha256=handoff["helperReadySha256"], handoffSha256=handoff["sha256"])
        window = modules["window_actions"].OwnedWindow(native)

        def bound_console(owned_window, exact):
            result = observe_console(owned_window, exact)
            require(result["receiptSha256"] == marker_pin, "console differs from terminal readiness")
            return result

        return modules["sorveglia"].finish(process, window, directory, terminal_binding,
            observe_console=bound_console, authority=observed, signed_review=signed_review,
            read_stable=collector.read_stable, marker=modules["terminale_console"].terminal_pin,
            terminal=modules["terminale"].capture_then_close)
