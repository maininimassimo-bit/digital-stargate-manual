"""Start the pinned, acquisition-only scientific bridge and retain its inputs."""
from contextlib import ExitStack, contextmanager
from hashlib import file_digest
import os
from pathlib import Path
import subprocess

from autorita_delegata import ControllerClaim
from conferma import require
from fonte_r4 import identity, open_record, record_identity
from vault_dpapi import NODE, NODE_PIN

BRIDGE="ponte-stdio.cjs"
PINS={
    BRIDGE:"1f3e7cb34d8a49d86b41f01b2f0e32cb73f320880069e3befcaa0bd3f8f19c82",
    "autorita.cjs":"7f9155968d2b6c8402f5dc73bff77206aa04646a12c8be590b4a42f7e3fed365",
    "ponte.cjs":"97ebdc44bc5d72ccdf14889204e9fe4a36268d41ca2271596149610f9e8e407d",
    "consumo.cjs":"784611b1be45b8b6942f0cc37f2ed1f3afd0c7e50353fcbaf9200525e65c6d36",
    "emittente.cjs":"c069e2f520633997be610d400b12267e023a4745954c59a2d47bdd418c41d80b",
    "lettore.cjs":"5437d6de448db5613a39efbb28fcb1dca7b30c22cec006033589df66e7fdd36c",
}


@contextmanager
def open_claim_controller(configuration):
    require(type(configuration) is dict and "validatedLaunchBindingSha256" not in configuration and
            configuration.get("installedLauncherSha256")==PINS[BRIDGE],"ZTF_CLAIM_CONFIGURATION")
    root=Path(__file__).parent
    original_root=identity(root,directory=True)
    require(root.resolve(strict=True)==root,"ZTF_CLAIM_ROOT")
    paths=[(NODE,NODE_PIN),*((root/leaf,pin) for leaf,pin in PINS.items())]
    with ExitStack() as held:
        checked=[]
        for path,pin in paths:
            original=identity(path)
            stream=held.enter_context(open_record(path))
            require(record_identity(os.fstat(stream.fileno()))==original and
                    file_digest(stream,"sha256").hexdigest()==pin and identity(path)==original,
                    "ZTF_CLAIM_RUNTIME_PIN")
            checked.append((path,original))
        require(identity(root,directory=True)==original_root,"ZTF_CLAIM_ROOT_DRIFT")
        process=subprocess.Popen([str(NODE),str(root/BRIDGE),"--claim-only"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            controller=ControllerClaim(process,configuration)
            yield controller
            require(controller.shutdown() is True,"ZTF_CLAIM_SHUTDOWN")
            process.stdin.close()
            require(process.wait(timeout=8)==0 and not process.stderr.read(),"ZTF_CLAIM_WORKER_EXIT")
            require(identity(root,directory=True)==original_root and
                    all(identity(path)==original for path,original in checked),"ZTF_CLAIM_RUNTIME_DRIFT")
        finally:
            if not process.stdin.closed:
                process.stdin.close()
            if process.poll() is None:
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=8)
            process.stdout.close()
            process.stderr.close()