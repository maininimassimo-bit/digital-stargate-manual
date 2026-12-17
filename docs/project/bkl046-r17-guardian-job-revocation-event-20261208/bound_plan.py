"""Read one pinned ordinary plan with Win32 no-replacement custody."""
from contextlib import ExitStack
from pathlib import Path

from budget_plan import read_reviewed_seconds
from release_custody import BasicInfo, StandardInfo, WindowsFiles


def read_bound_seconds(pin, *, project_root):
    root=Path(project_root)
    path=root/"OPERATION-PLAN.txt"
    if (not root.is_absolute() or type(pin) is not dict or set(pin)!={"path","sha256","byteLength"} or
            Path(pin["path"])!=path or type(pin["byteLength"]) is not int or
            not 0<pin["byteLength"]<=65536):
        raise ValueError("REVIEWED_PLAN_DESCRIPTOR")
    files=WindowsFiles()
    with ExitStack() as stack:
        for directory in (*reversed(root.parents), root):
            stack.enter_context(files.directory(directory))
        handle,stream=stack.enter_context(files.reader(path))
        basic=files.info(handle,0,BasicInfo)
        standard=files.info(handle,1,StandardInfo)
        if (basic.attributes&0x410 or standard.directory or standard.links!=1 or
                standard.delete_pending or standard.size!=pin["byteLength"]):
            raise ValueError("REVIEWED_PLAN_FILE_SHAPE")
        raw=stream.read(pin["byteLength"]+1)
        return read_reviewed_seconds(raw,expected_sha256=pin["sha256"],expected_bytes=pin["byteLength"])
