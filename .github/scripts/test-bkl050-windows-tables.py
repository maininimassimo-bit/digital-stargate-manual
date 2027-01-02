"""Run a browser UI Automation table check on a temporary, non-interactive Windows desktop."""
import os
from pathlib import Path
import subprocess
import sys
import uuid

import win32event
import win32process
import win32service

if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        import json
        script = Path(__file__).with_suffix(".cjs")
        if os.environ.get("DSG_UIA_SCOPE") == "search":
            script = script.with_name("test-bkl050-windows-search.cjs")
        elif os.environ.get("DSG_UIA_SCOPE") == "navigation":
            script = script.with_name("test-bkl050-windows-navigation.cjs")
        elif os.environ.get("DSG_UIA_SCOPE") == "planner":
            script = script.with_name("test-bkl050-windows-planner.cjs")
        elif os.environ.get("DSG_UIA_SCOPE") == "pdf":
            script = script.with_name("test-bkl050-windows-pdf.cjs")
        result = subprocess.run(["node", str(script)], capture_output=True, env=dict(os.environ, DSG_UIA_DESKTOP=sys.argv[3]))
        Path(sys.argv[2]).write_text(json.dumps([result.returncode, result.stdout.decode(), result.stderr.decode()]), encoding="utf8")
        sys.exit(result.returncode)
    import tempfile
    import json
    name = "DSG_BKL050_" + uuid.uuid4().hex
    desktop = win32service.CreateDesktop(name, 0, 0x0002 | 0x0080 | 0x0001 | 0x0040, None)
    startup = win32process.STARTUPINFO()
    startup.lpDesktop = name
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "results.json"
        args = [sys.executable, __file__, "--child", str(target), name]
        proc, thread, _, _ = win32process.CreateProcess(
            None, subprocess.list2cmdline(args), None, None, False,
            win32process.CREATE_NO_WINDOW, None, None, startup)
        win32event.WaitForSingleObject(proc, win32event.INFINITE)
        if not target.is_file():
            raise RuntimeError(win32process.GetExitCodeProcess(proc))
        code, out, err = json.loads(target.read_text(encoding="utf8"))
        sys.stdout.write(out)
        sys.stderr.write(err)
        sys.exit(code)
