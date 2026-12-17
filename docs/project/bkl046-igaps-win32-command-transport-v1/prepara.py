from hashlib import sha256
from pathlib import Path
import sys
base,primary,windows=map(Path,sys.argv[1:])
files={
  "owned_window.py":(windows/"owned_window.py","825ae0c43eb89ecaa8c16f4c791cb3d6036a29963952514609c05c52755abc1f"),
  "witness-edit.ps1":(primary/"witness-edit.ps1","a12b953a4dfb6aa3155f75889dacfadd7ca7a48dbbd992007b7d806deec62e61"),
  "win32_command_primitives.py":(primary/"command_transport.py","f3694707b7ec08d84545997ae5f59cbc8ec82c397182f44f2b216d9349fb35a4"),
}
for name,(path,pin) in files.items():
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    if name=="win32_command_primitives.py":
        source=raw.decode().split("class OwnedCommandTransport:")[0]
        raw=source.replace("from collect_binding import read_stable\n","").replace(
                "from dispatch_parent import encode, put\n","").encode()
    with (base/name).open("xb") as out:
        out.write(raw)
