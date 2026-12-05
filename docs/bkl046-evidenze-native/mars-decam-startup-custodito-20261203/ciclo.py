"""Run a single DECam attempt inside a live, already admitted R4 parent."""
from pathlib import Path
from uuid import uuid4


def require(condition, error):
    if not condition:
        raise ValueError(error)


class DecamAttempt:
    """Retain the original launch and scientific custody until observed exit."""

    def __init__(self, *, owner, starter, open_pipe, open_original, make_peer, make_parent,
                 observe_parent, assemble):
        self._owner = owner
        self._starter = starter
        self._open_pipe = open_pipe
        self._open_original = open_original
        self._make_peer = make_peer
        self._make_parent = make_parent
        self._observe_parent = observe_parent
        self._assemble = assemble
        self._used = False
        self._parent = None
        self._scope = None

    def run(self, *, scope, ack, grant, guardian_pid, storage_root, request, invocations,
            plan_raw, settings_raw, fragment, render, read, issue_start, consume_start,
            check_custody, check_capacity, parent_inputs, close_original,
            profile_seconds=20, stage_seconds=30):
        require(not self._used, "DECAM_ATTEMPT_ALREADY_USED")
        self._used = True
        scope = dict(scope)
        invocations = dict(invocations)
        endpoint = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
        nonce = uuid4().hex
        with self._observe_parent(scope=scope, ack=ack, grant=grant, guardian_pid=guardian_pid) as observe:
            payload, binding, report = self._assemble(
                plan_raw=plan_raw, settings_raw=settings_raw, fragment=fragment,
                scope=scope, ack=ack, grant=grant, guardian_pid=guardian_pid, request=request,
                invocations=invocations, endpoint=endpoint, nonce=nonce, storage_root=storage_root,
                observe=observe, render=render, read=read,
            )
            directory = Path(binding["directory"])
            public_scope = dict(binding["plan"]["scope"])
            self._scope = public_scope
            descriptor = binding["plan"]["descriptorSha256"]
            profile = binding["profile"]
            require(observe(scope) is True and check_custody() is True and
                    check_capacity(directory.parent) is True, "DECAM_ATTEMPT_SCOPE_BEFORE_START")
            directory.mkdir(exist_ok=False)
            with self._open_pipe(endpoint) as listener:
                listener.begin_accept()
                self._starter.prepare(
                    scope=scope, directory=directory, payload=payload, fragment=fragment,
                    render_report=report, observe=observe,
                    check_custody=check_custody, check_capacity=check_capacity,
                )
                permit = issue_start(dict(scope), dict(report))
                self._starter.start_prepared(permit, consume_start)
                child = self._owner.child
                require(child is not None, "DECAM_ATTEMPT_NO_ORIGINAL_CHILD")
                with self._open_original(child.pid) as original:
                    facts = original.observe()
                    require(facts["pid"] == child.pid and facts["session"] == public_scope["session"],
                            "DECAM_ATTEMPT_ORIGINAL_IDENTITY")
                    peer_scope = dict(public_scope, nonce=nonce, descriptorSha256=descriptor)

                    def live(candidate):
                        same = all(type(candidate.get(key)) is type(value) and candidate[key] == value
                                   for key, value in public_scope.items())
                        stage = candidate.get("field")
                        matches = (candidate in (public_scope, peer_scope) or
                                   (stage in invocations and candidate.get("invocation") == invocations[stage]))
                        return (same and matches and observe(scope) is True and
                                self._owner.child is child and child.poll() is None and
                                original.observe() == facts)

                    require(live(peer_scope), "DECAM_ATTEMPT_LOST_ORIGINAL")
                    peer = self._make_peer(original, launch_facts=facts, scope=peer_scope, assert_admitted=live)
                    connection = listener.accept(5)
                    require(live(peer_scope), "DECAM_ATTEMPT_LOST_ORIGINAL")
                    self._parent = self._make_parent(
                        connection, peer, directory=directory, scope=public_scope,
                        invocations=invocations, nonce=nonce, descriptor_sha256=descriptor,
                        settings=settings_raw, settings_sha256=profile["settingsSha256"],
                        gaia_sha256=profile["configuredGaiaSha256"], assert_live=live,
                        assert_profile_custody=lambda: live(peer_scope) and check_custody() is True,
                        **parent_inputs,
                    )
                    outcome = self._parent.run(profile_seconds=profile_seconds, stage_seconds=stage_seconds)
                    require(live(peer_scope), "DECAM_ATTEMPT_ORIGINAL_BEFORE_CLOSE")
                    terminal = self._parent.close_receipt()
                    require(terminal["observed"]["outcome"] == outcome, "DECAM_ATTEMPT_TERMINAL_OUTCOME")
                    closure = close_original(
                        directory=directory, read_terminal=self._parent.close_receipt,
                        child=child, facts=dict(facts), scope=dict(peer_scope),
                        binding_sha256=report["bindingSha256"], assert_live=lambda: live(peer_scope),
                        assert_lease=lambda: observe(scope) is True,
                    )
                    require(closure["windowGone"] is True and closure["originalExit"]["pid"] == child.pid and
                            closure["originalExit"]["creationFiletime"] == facts["creationFiletime"] and
                            closure["originalExit"]["originalHandleExitCode"] == 0 and
                            self.release_artifacts_after_exit() == 0 and observe(scope) is True,
                            "DECAM_ATTEMPT_CLOSE_UNPROVEN")
                    return outcome, closure

    def release_artifacts_after_exit(self):
        """Close file handles after exit of the retained process. Never release the R4 lease."""
        observed = self._owner.observe()
        require(observed["state"] == "ORIGINAL_CHILD_EXIT_OBSERVED" and
                type(observed["exitCode"]) is int and observed["originalObjectAndChannelsPreserved"] is True,
                "DECAM_ATTEMPT_ORIGINAL_EXIT_UNPROVEN")
        if self._parent is not None:
            self._parent.release_original(lambda scope: scope == self._scope and self._owner.observe() == observed)
        self._starter.release_original(lambda owner: owner is self._owner and owner.observe() == observed)
        return observed["exitCode"]
