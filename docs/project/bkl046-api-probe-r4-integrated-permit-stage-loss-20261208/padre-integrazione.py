"""Route only the common lease/output paths to the Windows NTFS integration fixture."""
import copy
import _winapi
import subprocess
from hashlib import sha256
import os
import time
from pathlib import Path
import stat
import sys

WORK=Path("O:/dsg-shared-runtime-v3")
COMMON=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
EXTERNAL={"coordinator.py","original-parent-adapter.cjs","MANIFEST-R4.json","ARB-R4.md","RQ-R4.md"}


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def scratch(name):
    result=Path(name).resolve(strict=True)
    need(result.parent==WORK and result.name.startswith("DSG-integrated-") and
         not result.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "FIXTURE_CONTAINMENT")
    return result


def main():
    scratch_arg, common_arg, entry, *args=sys.argv[1:]
    operation=scratch(scratch_arg)
    fixture_common=Path(common_arg).resolve(strict=True)
    need(fixture_common.name=="common-source" and scratch(fixture_common.parent)==fixture_common.parent,"FIXTURE_COMMON")
    state=operation/"state"
    need(state.is_dir() and state.resolve(strict=True)==state,"FIXTURE_STATE")
    need(len(args)==4 and len(entry)<10000 and
         sha256(entry.encode("ascii")).hexdigest()==os.environ["DSG_FIXTURE_ENTRY_SHA256"],"FIXTURE_ENTRY")

    spawn = _winapi.CreateProcess
    node = Path(os.environ["DSG_FIXTURE_NODE"]).resolve(strict=True)
    runner = Path(__file__).with_name("testimone.cjs").resolve(strict=True)
    need(node.name.casefold()=="node.exe" and sha256(runner.read_bytes()).hexdigest()=="0b3679c17390738b25eaf0b97096438da3bd90eaacf27a507c7d02c5043910e0","FIXTURE_NODE")
    executable = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
    expected = None
    called = False

    def redirect(image, command, *settings):
        nonlocal called
        need(not called and expected is not None and image is None and command == expected[0],"FIXTURE_SPAWN_SCOPE")
        called = True
        argv = [str(node),str(runner),str(expected[1]),str(operation)]
        return spawn(str(node),subprocess.list2cmdline(argv),*settings)

    def isolate(event, parameters):
        nonlocal expected
        if event=="subprocess.Popen":
            image, argv, working, environment = parameters
            work=Path(working)
            entry=work/"entry.js"
            command=subprocess.list2cmdline([executable.as_posix(),'-n','--automation-mode',
                '--no-startup-scripts','--no-startup-check-updates','-r='+entry.as_posix()])
            need(expected is None and image is None and work.parent==operation/"native-api-probe-operations"
                 and len(work.name)==32 and all(ch in "0123456789abcdef" for ch in work.name) and argv==command,
                 "FIXTURE_NATIVE_INTENT")
            expected=(command, entry)
        if event in ("os.system","os.startfile","os.exec","os.spawn"):
            raise RuntimeError("PROCESS_START_OUTSIDE_FIXTURE")
        if event=="open" and isinstance(parameters[0],(str,bytes)):
            path=Path(os.fsdecode(parameters[0]))
            need(not path.is_relative_to(COMMON/"state"),"CANONICAL_REGISTRY_READ_FORBIDDEN")

    _winapi.CreateProcess=redirect
    sys.addaudithook(isolate)

    class FixtureCommonPath(type(COMMON)):
        def __truediv__(self, value):
            relative=Path(value)
            if relative.parts and relative.parts[0]=="state":
                return state.joinpath(*relative.parts[1:])
            return super().__truediv__(value)

    def intercept(frame,event,_):
        if event!="call" or frame.f_code.co_name!="run_parent" or \
                frame.f_globals.get("__name__")!="tools.scientific_transients.probe_parent_run":
            return
        sys.settrace(None)
        from tools.scientific_transients import probe_own_admission as own,probe_parent_factory as factory
        from tools.scientific_transients.release_custody import WindowsFiles

        need(own.ROOT==COMMON/"state" and factory.COMMON==COMMON and factory.W==WORK,"FIXTURE_BASELINE")
        original=copy.deepcopy(factory.pins.EXTERNAL_CODE_ROWS)
        need({Path(row["path"]).name for row in original}==EXTERNAL and
             all(Path(row["path"]).parent==COMMON for row in original),"FIXTURE_SOURCES")
        mapped=[dict(row,path=(fixture_common/Path(row["path"]).name).as_posix()) for row in original]
        mapped_by_name={Path(row["path"]).name:row for row in mapped}
        api=WindowsFiles()

        def guarded_read(path, root, *, limit, reservation_id=None, source_pin=None):
            leaf, root=Path(path),Path(root)
            if root==fixture_common:
                need(leaf.parent==fixture_common and leaf.name in EXTERNAL and limit==1048576 and
                     reservation_id is None and source_pin==mapped_by_name[leaf.name],"FIXTURE_SOURCE_ACCESS")
                with api.reader(leaf) as (handle, stream):
                    file=api.info(handle,1,factory_read_standard)
                    need(not file.directory and file.links==1 and 0<file.size<=limit,"FIXTURE_SOURCE_SHAPE")
                    raw=stream.read(limit+1)
                    need(len(raw)==source_pin["byteLength"]==file.size and sha256(raw).hexdigest()==source_pin["sha256"],
                         "FIXTURE_SOURCE_PIN")
                return raw
            allowed={"active.json"}
            if reservation_id is not None:
                need(own.reservation(reservation_id),"FIXTURE_RESERVATION")
                allowed.update({reservation_id+"-acquired.json",reservation_id+"-original.json"})
            need(root==state and leaf.parent==state and leaf.name in allowed and
                 limit==4096 and source_pin is None,"FIXTURE_STATE_ACCESS")
            with api.reader(leaf) as (handle, stream):
                _, raw=api.snapshot(handle,stream)
                return raw

        from tools.scientific_transients.release_custody import StandardInfo as factory_read_standard

        for row in mapped:
            guarded_read(row["path"],fixture_common,limit=1048576,source_pin=row)
        if os.environ.get("DSG_FIXTURE_LOSE_CUSTODIAN") == "1":
            original_publish = factory.publish_effects

            def publish_with_pause(workspace, value, verify):
                checks = 0

                def observe_verify():
                    nonlocal checks
                    checks += 1
                    if checks != 2:
                        return verify()
                    leaves = list(Path(workspace).glob("*.pending"))
                    final = Path(workspace) / "native-effects-permit.bin"
                    need(len(leaves)==1 and not final.exists(), "FIXTURE_EXCLUSIVE_STAGE")
                    with (operation / "stage-hold.json").open("x", encoding="ascii") as file:
                        file.write(leaves[0].name)
                    limit = time.monotonic() + 15
                    while not (operation / "continue-publication").is_file():
                        need(time.monotonic() < limit, "FIXTURE_CUSTODIAN_WAIT")
                        time.sleep(0.01)
                    try:
                        return verify()
                    except RuntimeError as exc:
                        need(str(exc)=="R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED", "FIXTURE_LOSS_REASON")
                        with (operation / "stage-refusal").open("x", encoding="ascii") as file:
                            file.write(str(exc))
                        raise

                return original_publish(workspace, value, observe_verify)

            factory.publish_effects = publish_with_pause

        own.ROOT=state
        own.read_local_coordinator_file=guarded_read
        factory.COMMON=FixtureCommonPath(fixture_common)
        factory.W=operation
        factory.pins.EXTERNAL_CODE_ROWS=mapped

    sys.settrace(intercept)
    sys.argv=["-c",*args]
    exec(compile(entry,"<verified fixture bootstrap>","exec"),{"__name__":"__main__"})


if __name__=="__main__":
    main()
