"""Own the scientific-window fixture until the fixture process actually exits."""
from pathlib import Path
import subprocess
import sys

folder, node, nonce = sys.argv[1:]
fixture = Path(__file__).with_name("testimone.py")
process = subprocess.Popen([sys.executable, "-I", "-B", "-S", str(fixture), folder, "owned", node, nonce],
                           stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
raise SystemExit(process.wait(timeout=30))
