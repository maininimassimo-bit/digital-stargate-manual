"""Exercise the actual Node authority protocol from the original Python fixture parent."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0,"O:/BKL046-MARS-DECam-canale-scientifico-20261203")
from autorita_padre import ParentAuthority
sys.path.pop(0)


class SignedBroker:
    def __init__(self,*,root,registry,scope,grant,mode):
        sid=next(csv.reader(subprocess.check_output(
            [r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"]).decode("oem").splitlines()))[-1]
        local=Path(__file__).parent
        node=shutil.which("node.exe")
        self._process=subprocess.Popen([node,str(local/"broker-fixture.cjs"),str(local/"broker-fixture.cjs"),
                                        sys.executable,sid],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            self._send(json.dumps(dict(root=str(root),registry=str(registry),scope=scope,grant=grant,mode=mode)))
            ready=self._receive()
            self.channel=ParentAuthority(self._process.stdout,self._process.stdin,scope)
            assert self.channel.verify_reviewed_trial(ready["descriptorSha256"],ready["ui"]) is True
        except BaseException:
            self.close()
            raise

    def _send(self,line):
        self._process.stdin.write(line.encode()+b"\n")
        self._process.stdin.flush()

    def _receive(self):
        raw=self._process.stdout.readline(8193)
        assert 0<len(raw)<=8192 and raw.endswith(b"\n")
        return json.loads(raw)

    def report(self):
        self._send("REPORT")
        return self._receive()

    def close(self):
        self._process.stdin.close()
        try:
            assert self._process.wait(timeout=8)==0
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait(timeout=5)
            raise
        finally:
            self._process.stdout.close()
