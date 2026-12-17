from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

root = Path(sys.argv[1])
history = json.loads(Path(sys.argv[2]).read_bytes())
launcher = Path(sys.argv[3])
image = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
source = launcher.read_bytes()
assert b"'-r='+str(entry)" in source
rows = []
for run in history["runs"]:
    location = root / ("api-probe-" + run["operation"]) / "operation-prefinal.zip"
    assert sha256(location.read_bytes()).hexdigest() == run["prefinalArchiveSha256"]
    with ZipFile(location) as archive:
        items = archive.infolist()
        assert len(items) == 313 and len({m.filename for m in items}) == 313
        assert sum(m.file_size for m in items) <= 20 * 1024 * 1024
        names = ("terminal-evidence-windowbinding.bin", "ui-review-0001-windowbinding.bin",
                 "ui-terminal-window.bin")
        windows = [json.loads(archive.read("operation/" + name)) for name in names]
        assert windows[0] == windows[1] == windows[2]
        window = windows[0]
        context = window["context"]
        assert context["imageSha256"] == image and context["pid"] == run["pixInsightPid"]
        assert context["reservation"] == run["reservation"]
        assert context["entrySha256"] == sha256(archive.read("operation/entry.js")).hexdigest()
        assert set(window) == {"context", "hwnd", "app", "session"}
        matches = [item.filename for item in items if item.file_size == len(source)
                   and archive.read(item.filename) == source]
        rows.append({"archiveSha256": run["prefinalArchiveSha256"],
                     "sameInstalledImage": True, "windowRecordsAgree": True,
                     "entrySha256": context["entrySha256"],
                     "persistedWindowFields": sorted(window),
                     "launcherSourcePresentByBytes": bool(matches)})
print(json.dumps({"reviewedArchivedRuns": rows, "scriptAtStartupSourceSha256": sha256(source).hexdigest(),
                  "windowsControlSelectorQualified": False, "pixInsightStarted": False}, indent=2))
