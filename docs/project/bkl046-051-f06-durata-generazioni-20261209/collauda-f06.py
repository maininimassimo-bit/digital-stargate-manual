"""Exercise the pinned observer with canonical policy structure and temporary files."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


stage, candidate = map(Path, sys.argv[1:])
binding = json.loads((stage / "review-subject.json").read_bytes())["bootstrapBinding"]
loader = stage / "package" / "loader.py"
assert sha256(loader.read_bytes()).hexdigest() == binding["loaderSha256"]
sources = runpy.run_path(str(loader))["VerifiedSources"](
    (stage / "package" / "sources.json").read_bytes(), binding["sourcesManifestSha256"]
)
sources.install()
from tools.scientific_transients import r4_parent_observer as parent


def raw(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def expect(check, name):
    try:
        check()
    except ValueError as exc:
        assert str(exc) == name, (str(exc),name)
    else:
        raise AssertionError(name)


code = candidate.read_bytes()
code_pin = sha256(code).hexdigest()
assert code_pin == "2c3c65e47fea06a86bdf2e6acbc0559d6e87469d1c4473c950880625b7e1bd76"
with tempfile.TemporaryDirectory(prefix="f06-r4-parent-observer-") as directory:
    root = Path(directory).resolve()
    state, manifest, current = root/"state-v2",root/"MANIFEST-R4.json",root/"CURRENT.json"
    code_file = root/"coordinator.py"
    state.mkdir()
    code_file.write_bytes(code)
    rows = [{"Path":str(code_file),"Hash":code_pin},
            {"Path":str(root/"original-parent-adapter.cjs"),"Hash":"a"*64}]
    manifest.write_bytes(raw(rows))
    binary = parent.coordinator_module(code_pin,root=root)
    root_source = Path(sys.argv[2]).parent
    for name in ("registry_binding.py","identita.py"):
        (root/name).write_bytes((root_source/name).read_bytes())
    api = binary.WindowsFiles()
    lock_path = state / "host.lock"
    lock_path.touch()
    previous = root / "state"
    previous.mkdir()
    previous_lock = previous / "host.lock"
    previous_lock.touch()
    previous_lock.chmod(0o444)
    policy_module = binary.pinned_registry_module("registry_binding.py")
    previous_chain, previous_id = policy_module["identity_fields"](api, previous, vars(binary))
    marker = root / "GENERATION.json"
    with ExitStack() as held:
        ancestry = [binary.identity_record(api.identity(held.enter_context(api.directory(path))))
                    for path in (*reversed(state.parents), state)]
        witness = api.open(lock_path,0x80,7,0)
        try:
            lock = binary.identity_record(api.identity(witness))
        finally:
            assert api.close_handle(witness)
    marker.write_bytes(raw({"old":binary.identity_record(previous_id),"new":lock}))
    with api.reader(marker) as (handle, stream):
        marker_id = binary.identity_record(api.snapshot(handle, stream)[0][0])
    doc = dict(protocol="DSG_PI_COMMON_COORDINATION_R4", identityProtocol="DSG_PARENT_IDENTITY_FD3_V2",
               state="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS",root=str(root), sharedState=str(state),
               manifest=str(manifest), participants=["BKL-046","BKL-049","BKL-051"],
               newScientificPlanBindingRequired=True, processAdoptionAllowed=False,
               recoveryOrAutomaticRetryProvided=False, manifestSha256=sha256(manifest.read_bytes()).hexdigest(),
               reviewedGuardianSha256=code_pin,archiveObserver=dict(protocol="DSG_R4_ARCHIVE_OBSERVER_V1",
                                                                   stateIds=ancestry,lockId=lock,archiveId=ancestry[0]))

    def observe(value):
        current.write_bytes(raw(value))
        return json.dumps(dict(protocol="DSG_R4_GENERATION_IDENTITY_V1",
            previousChain=list(map(binary.identity_record,previous_chain)),previousLock=binary.identity_record(previous_id),
            selectorId=marker_id,selectorSha256=sha256(marker.read_bytes()).hexdigest(),
            next=dict(protocol="DSG_R4_REGISTRY_IDENTITY_V1",statePath=str(state),stateChain=ancestry,
                      lock=lock,currentSha256=sha256(current.read_bytes()).hexdigest())))

    policy = observe(doc)
    expect(lambda:parent.verify_installation(root,json.dumps(json.loads(policy)["next"])),
           "F06_R4_GENERATION_POLICY_REQUIRED")
    expected = parent.verify_installation(root,policy)
    assert expected[:2] == (sha256(current.read_bytes()).hexdigest(),code_pin)
    assert callable(parent.coordinator_module(expected[1],root=root).toolhelp)
    code_file.write_bytes(code+b"\n")
    expect(lambda:parent.coordinator_module(code_pin,root=root),"INSTALLED_COORDINATOR_HASH_MISMATCH")
    code_file.write_bytes(code)
    manifest.write_bytes(raw(rows)+b" ")
    expect(lambda:parent.verify_installation(root,policy),"F06_R4_INSTALLED_PIN:MANIFEST-R4.json")
    manifest.write_bytes(raw(rows))
    expect(lambda:parent.verify_installation(root,observe(dict(doc,state="DRAFT_UNATTESTED_COMMON_COORDINATION"))),
           "F06_R4_CURRENT_SCOPE")
    expect(lambda:parent.verify_installation(root,observe(dict(doc,archiveObserver=dict(doc["archiveObserver"],lockId=ancestry[0])))),
           "F06_R4_CURRENT_OBSERVER")
    expect(lambda:parent.verify_installation(root,policy),"F06_R4_INSTALLED_PIN:CURRENT.json")

    # Exercise same-run drift without opening process handles or reading a live reservation.
    policy = observe(doc)
    parent.ROOT = root
    parent.read_registry_policy = lambda: policy
    original_loader = parent.coordinator_module
    parent.coordinator_module = lambda pin: original_loader(pin,root=root)
    reservation="12345678-2222-4333-a444-123456789abc"
    records = dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-051",operation=parent.OPERATION,
                   reservation=reservation,coordinatorPid=112,startedUTC="2026-12-09T12:00:00+00:00")
    (state/"active.json").write_bytes(raw(records))
    (state/(reservation+"-acquired.json")).write_bytes(raw(records))
    (state/(reservation+"-original.json")).write_bytes(raw(dict(pid=113,creationFiletime=121,callerPid=111)))
    # Keep real pinned state and record reads. Substitute only process observation.
    def records_only(observed, toolhelp, **fields):
        assert observed == state and fields["reservation"] == reservation
        active, acquired, original = parent.read_records(observed, fields["guardian_pid"])
        assert active[0] == acquired[0] == raw(records)
        return original[0]
    parent._observe = records_only
    observer = parent.make_read_live(reservation=reservation,guardian_pid=112,
                                     active_sha256="b"*64,original_sha256="c"*64)
    guard = api.open(lock_path,0xC0000000,0,0)
    try:
        assert json.loads(observer())["pid"] == 113
    finally:
        assert api.close_handle(guard)

    original = state / "original.lock"
    lock_path.rename(original)
    lock_path.touch()
    expect(observer,"R4_BIND_LOCK_IDENTITY")
    lock_path.unlink()
    original.rename(lock_path)
    prior_marker = marker.with_suffix(".original")
    marker.rename(prior_marker)
    marker.write_bytes(prior_marker.read_bytes())
    expect(observer,"R4_GENERATION_SELECTOR_CHANGED")
    marker.unlink()
    prior_marker.rename(marker)
    (previous/"active.json").write_bytes(b"fixture prior reservation")
    expect(observer,"R4_GENERATION_PREVIOUS_RESERVATION_PRESENT")
    (previous/"active.json").unlink()
    backup = root / "state-original"
    state.rename(backup)
    state.mkdir()
    (state/"host.lock").touch()
    expect(observer,"R4_BIND_STATE_IDENTITY")
    (state/"host.lock").unlink()
    state.rmdir()
    backup.rename(state)

    broken = dict(doc,archiveObserver=dict(doc["archiveObserver"]))
    del broken["archiveObserver"]["archiveId"]
    policy = observe(broken)
    expect(parent.make_read_live(reservation=reservation,guardian_pid=112,
                                 active_sha256="b"*64,original_sha256="c"*64),
           "R4_REGISTRY_OBSERVER_REQUIRED")
    policy = observe(doc)
    policy = observe(dict(doc,fixtureChanged=True))
    expect(observer,"F06_R4_INSTALLATION_CHANGED")
    previous_lock.chmod(0o666)

print(json.dumps(dict(pinnedCoordinatorLoaded=True,oldCurrentRejected=True,observerConflictRejected=True,
                      changedManifestRejected=True,changedCoordinatorRejected=True,inRunPolicyDriftRejected=True,
                      actualRecordsReadUnderIdentityCustody=True, foreignStateRejected=True, foreignLockRejected=True,
                      missingArchiveIdRejected=True, exclusiveGuardianModePreserved=True,
                      historicalPolicyRejected=True, sameBytesSelectorReplacementRejected=True,
                      previousReservationRejected=True,
                      canonicalStateAccessed=False,admissionRequested=False,pixInsightStarted=False),sort_keys=True))
