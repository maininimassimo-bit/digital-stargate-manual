"""Route only the common lease/output paths to the Windows NTFS integration fixture."""
import copy
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys
import time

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

    def isolate(event, parameters):
        if event in ("subprocess.Popen","os.system","os.startfile","os.exec","os.spawn"):
            raise RuntimeError("PROCESS_START_OUTSIDE_PREPARE")
        if event=="open" and isinstance(parameters[0],(str,bytes)):
            path=Path(os.fsdecode(parameters[0]))
            need(not path.is_relative_to(COMMON/"state"),"CANONICAL_REGISTRY_READ_FORBIDDEN")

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
        from tools.scientific_transients.launch_custody import OriginalLaunchCustody

        original_start = OriginalLaunchCustody.spawn_original_once

        def park_before_start(owner, spawn_original, *args):
            with (operation / "start-at-custody-boundary").open("x", encoding="ascii") as marker:
                marker.write("REACHED")
            deadline = time.monotonic() + 30
            while not (operation / "resume-custody-boundary").is_file():
                need(time.monotonic() < deadline, "FIXTURE_BOUNDARY_TIMEOUT")
                time.sleep(0.01)

            def audited_spawn(*native_args):
                with (operation / "unexpected-native-callback").open("x", encoding="ascii") as marker:
                    marker.write("CALLBACK_REACHED")
                raise RuntimeError("PROCESS_START_OUTSIDE_FIXTURE")

            try:
                return original_start(owner, audited_spawn, *args)
            except RuntimeError as error:
                need(str(error) == "R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED" and owner.attempted and owner.spawned is None,
                     "FIXTURE_EXACT_REFUSAL")
                with (operation / "custody-boundary-refusal").open("x", encoding="ascii") as marker:
                    marker.write(str(error))
                raise

        OriginalLaunchCustody.spawn_original_once = park_before_start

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
