"""Check what the slot-221 guard actually permits and what the native archive proves."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

PROFILE = "ff7933337467d6b434da5dd003bb700d4f21306d42f811b93acac23c23df6297"
SETTINGS = "a42f265700132f4d679cdbcc598a2c37065c737596854e8e5ada3babb07f7bde"
HISTORICAL = {
    "start-intent.json":"fbaf84d523a758dfd06eee8eec874cd193768d634eab1583f9112467772e3a56",
    "osservazione.json":"667b3e491a375e064913a703379e6a70e253dca4ecd102e14f1583d0e6a1d3ac",
    "uscita-amministrativa.json":"374fd28797f01efb3c9309769470a4e01105e67f89015df79b96dc9834a7a2e6",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def read(path, pin):
    raw=path.read_bytes()
    require(digest(raw)==pin,"PIN:"+path.name)
    return raw


def run(candidate, guard_path, archive, package, workspace, output):
    history={name:json.loads(read(archive/name,pin)) for name,pin in HISTORICAL.items()}
    launch, observation, ended=[history[name] for name in HISTORICAL]
    require(launch["reservation"]==observation["reservation"]==ended["reservation"]
            and observation["creationFiletime"]==ended["creationFiletime"]
            and observation["pid"]==ended["pid"] and ended["observedViaHeldHandle"],"NATIVE_HISTORY_IDENTITY")
    require("-n" in launch["argv"] and not any(arg.startswith("--new=221") for arg in launch["argv"])
            and observation["markerObserved"] is False,"UNEXPECTED_HISTORICAL_PROFILE_SCOPE")
    profile=json.loads(read(candidate/"riscontro-profilo-candidato.json",PROFILE))
    require(profile["settingsSlotFile"]=="core-221-pxi.settings" and profile["slot"]==221,"PROFILE_SLOT")
    scope={"__name__":"settings_fixture"}
    exec(compile(read(guard_path,SETTINGS),str(guard_path),"exec"),scope)
    locks,safe=scope["load_windows_locks"](package)
    names=tuple(profile["existingSettingsSha256"])
    workspace.mkdir()
    refusals={}

    def reject(label,message,action):
        try:
            action()
        except ValueError as exc:
            require(str(exc)==message,"WRONG_REFUSAL:"+label+":"+str(exc))
        else:
            raise ValueError("ACCEPTED:"+label)
        refusals[label]=message

    for case, created in (("slotAppeared","core-221-pxi.settings"),
                          ("foreignPrefsAppeared","core-222-pxi.settings"),
                          ("unchanged",None)):
        root=workspace/case
        root.mkdir()
        expected={}
        for i,name in enumerate(names):
            payload=f"synthetic preference {case} {i}\n".encode()
            (root/name).write_bytes(payload)
            expected[name]=digest(payload)
        fixture=json.dumps(dict(profile,existingSettingsSha256=expected),sort_keys=True).encode()
        held=scope["SettingsCustody"](raw_profile=fixture,profile_pin=digest(fixture),root=root,
                  assert_scope=lambda:True,locks=locks,safe_path=safe)
        held.acquire()
        try:
            require(held.arguments()==tuple(profile["candidateArguments"]),"BASELINE_ARGUMENTS")
            if created:
                with (root/created).open("xb") as stream:
                    stream.write(b"synthetic created preference\n")
                error="PI_PROFILE_SLOT_OCCUPIED" if case=="slotAppeared" else "PI_PROFILE_INVENTORY_CHANGED"
                reject(case,error,held.check)
            else:
                held.check()
            reject(case+"ExitUnproven","PI_PROFILE_EXIT_UNPROVEN",
                   lambda:held.release(assert_original_exit=lambda:False))
        finally:
            held.release(assert_original_exit=lambda:True)
        require(all(digest((root/name).read_bytes())==expected[name] for name in names),
                "ORDINARY_FIXTURE_CHANGED")
    result={"schema":"BKL046_MARS_DECAM_221_SLOT_WRITE_BOUNDARY_V1",
            "historicalMARSNativeProcess":True,"historicalMARSNew221Used":False,
            "historicalMARSReachedPjsrMarker":False,
            "historicalArtifactsSha256":HISTORICAL,"settingsModuleSha256":SETTINGS,
            "currentCandidateProfileSha256":PROFILE,"fixtureOriginalSettingsUnchanged":True,
            "refusals":refusals,"nativeStartupWriteTargetsVerified":False,
            "pixInsightStarted":False,"canonicalAdmission":False}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
