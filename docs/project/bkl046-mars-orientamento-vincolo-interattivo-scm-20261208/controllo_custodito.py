"""Keep one authorized orientation authority alive under launcher custody."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import os
import subprocess

from avvia_sonda import ProbeFiles
from conferma import PIN, require
from custodia_launcher import hold_launcher
from fonte_r4 import identity
from permessi_sonda import ProbeControllerClaim
from preflight_autorita import signed_configuration

BRIDGE = "probe/ponte-sonda.cjs"


class HeldController:
    def __init__(self, process, configuration, verify):
        self._process = process
        self._claim = ProbeControllerClaim(process, configuration)
        self._verify = verify

    def preflight(self):
        self._verify()
        require(self._process.poll() is None, "ZTF_HELD_AUTHORITY_PROCESS")
        return True

    def acquire(self):
        self.preflight()
        claim = self._claim.acquire()
        self.preflight()
        return claim

    def bind(self, authority, claim):
        self.preflight()
        bound = self._claim.bind(authority, claim)
        self.preflight()
        return bound

    def shutdown(self):
        require(self._claim.shutdown() is True, "ZTF_HELD_AUTHORITY_SHUTDOWN")


def _finish_worker(process):
    process.stdin.close()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)
    finally:
        process.stdout.close()
        process.stderr.close()


@contextmanager
def hold_controller(*, package_root, manifest_name, manifest_sha256, schema, required_members,
                    node, node_sha256, assets, packets, trust_sha256, claim_directory, claim_identity):
    root, node = Path(package_root), Path(node)
    bridge = root.joinpath(*BRIDGE.split("/"))
    asset_paths = {name: Path(path) for name, path in assets.items()}
    manifest = root / manifest_name
    require(asset_paths.get("launcherSha256") == manifest and node.resolve(strict=True) == node and
            node.is_absolute() and PIN.fullmatch(node_sha256), "ZTF_HELD_AUTHORITY_CONFIGURATION")
    with ExitStack() as stack:
        confirm = stack.enter_context(hold_launcher(
            root, manifest_name, manifest_sha256, schema, (*required_members, BRIDGE)))
        config = signed_configuration(asset_paths, packets, trust_sha256, claim_directory, claim_identity)
        require(config["installed"]["launcherSha256"] == manifest_sha256, "ZTF_HELD_AUTHORITY_MANIFEST")
        files = stack.enter_context(ProbeFiles(root, confirm))
        for name, path in asset_paths.items():
            if path != manifest:
                files.hold(path, identity(path)[3], config["installed"][name])
        files.hold(node, identity(node)[3], node_sha256)
        files.verify()
        env={name:os.environ[name] for name in ("SystemRoot","WINDIR") if name in os.environ}
        process = subprocess.Popen([str(node), str(bridge)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env,
                                   stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        stack.callback(_finish_worker, process)
        controller = HeldController(process, config, files.verify)
        controller.preflight()
        yield controller, config
        controller.preflight()
        controller.shutdown()
        require(process.wait(timeout=5) == 0 and not process.stderr.read(),
                "ZTF_HELD_AUTHORITY_PROCESS")
