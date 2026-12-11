from hashlib import sha256
import json
from pathlib import Path
import sys


def guard(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def write(root, name, value):
    with (root/name).open("xb") as writer:
        writer.write(value.encode() if isinstance(value,str) else value)


def once(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Expected single source boundary: {old}")
    return source.replace(old,new)


def main(prior, target):
    base = guard(prior/"attesta.py","c335e2a32b357840b446398a5ebbab2e7061491d67f8989833a38dba6f11c825").decode()
    base = once(base,'\ndef load_stdio():','''
class SynchronousCreationRefusal(RuntimeError):
    """CreateProcessAsUserW failed without returning a child process."""

    def __init__(self, winerror):
        self.winerror = winerror
        super().__init__(f"CreateProcessAsUserW declined with Win32 {winerror}")


def load_stdio():''')
    marker = '        "    return dict(exitCode=int(result.value), marker=":'
    base = once(base,marker,'''
        "                    must(create(token, str(exe), cmd, None, None, True, flags, None, str(work), ct.byref(start), ct.byref(process)))":
            "                    ct.set_last_error(0)\\n"
            "                    if not create(token, str(exe), cmd, None, None, True, flags, None, str(work), ct.byref(start), ct.byref(process)):\\n"
            "                        winerror = ct.get_last_error()\\n"
            "                        if process.process or process.thread or process.pid or process.tid or not winerror:\\n"
            "                            raise RuntimeError('Creation failed with uncertain child state')\\n"
            "                        raise SynchronousCreationRefusal(winerror)",
'''+marker)
    base = once(base,'__name__="station_attestation_stdio")','__name__="station_attestation_stdio",\n                 SynchronousCreationRefusal=SynchronousCreationRefusal)')
    write(target,"attesta.py",base)
    raw = guard(prior/"protocollo.json","70d71e27e4131f58fc27f20651aeb57db3684b2c62e94fdd824b68cef7651abb")
    plan = json.loads(raw)
    plan["schema"]="BKL046_R18_PRIVATE_STATION_RETAINED_RUNTIME_V3"
    plan["attestation"]=sha256(base.encode()).hexdigest()
    plan["method"]+=" Capture synchronous refusal at the child-creation syscall, stop the matrix, retain prior results and return nonzero only after writing the report and confirming broker exit and station retirement."
    raw=(json.dumps(plan,indent=2,sort_keys=True)+"\n").encode()
    write(target,"protocollo.json",raw)
    driver = guard(prior/"diagnostica.py","1d8900f6429922261fc5da4b72c877b0d70b1df87639de022d7d66d708adb1bd").decode()
    driver = once(driver,"70d71e27e4131f58fc27f20651aeb57db3684b2c62e94fdd824b68cef7651abb",sha256(raw).hexdigest())
    driver = once(driver,'    write_report(output, dict(result, retainedRuntimeReadbackMatched=True))',
                  '    write_report(output, dict(result, retainedRuntimeReadbackMatched=True))\n    if result["synchronousCreationRefusal"] is not None:\n        raise SystemExit(2)')
    driver = once(driver,'    records, checks, child_rounds = [], {}, []','    records, checks, child_rounds = [], {}, []\n    creation_refusal = None')
    old = '''                        identity = attestation["attest"](launch_python, scope, token, sids, runtime/"python.exe",
                                                         work, work/f"{profile}-{label}-identity",
                                                         session, station, "Fixture",
                                                         allow_preinterpreter_denial=profile == "restricted" and label == "roleAbsent")'''
    new = '''                        try:
                            identity = attestation["attest"](launch_python, scope, token, sids, runtime/"python.exe",
                                                             work, work/f"{profile}-{label}-identity",
                                                             session, station, "Fixture",
                                                             allow_preinterpreter_denial=profile == "restricted" and label == "roleAbsent")
                        except attestation["SynchronousCreationRefusal"] as refusal:
                            raise MatrixCreationRefusal(profile, label, refusal.winerror) from refusal'''
    driver=once(driver,old,new)
    driver=once(driver,'            raise ValueError("The station ACLs did not discriminate the restricted role")\n    finally:',
                '            raise ValueError("The station ACLs did not discriminate the restricted role")\n    except MatrixCreationRefusal as error:\n        creation_refusal = error.evidence\n    finally:')
    driver=once(driver,'    qualified = next(x["proof"] for x in child_rounds if x["profile"] == "restricted" and x["station"] == "roleGranted")',
                '    qualified = next((x["proof"] for x in child_rounds if x["profile"] == "restricted" and x["station"] == "roleGranted"), None)')
    driver=once(driver,'                restrictedSameChildStationAndLibrariesPassed=qualified["userObjectsVerified"]',
                '                synchronousCreationRefusal=creation_refusal,\n                restrictedSameChildStationAndLibrariesPassed=creation_refusal is None and qualified is not None and qualified["userObjectsVerified"]')
    driver=once(driver,'\ndef run_live(','''
class MatrixCreationRefusal(RuntimeError):
    def __init__(self, profile, station, winerror):
        self.evidence = dict(profile=profile, station=station, api="CreateProcessAsUserW",
                             winerror=winerror, childCreated=False, interpreterVerified=False,
                             userObjectsVerified=False)
        super().__init__("Child matrix stopped after synchronous creation refusal")


def run_live(''')
    driver=driver.replace("STATION_RETAINED_RUNTIME_V2","STATION_RETAINED_RUNTIME_V3").replace("STATION_RETAINED_PREFLIGHT_V2","STATION_RETAINED_PREFLIGHT_V3")
    write(target,"diagnostica.py",driver)
    write(target,"broker.py",guard(prior/"broker.py","f42a31bceca62571d1f3d17432591d07931c8fcfa09e703cb6b73433d0a0fcdf"))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
