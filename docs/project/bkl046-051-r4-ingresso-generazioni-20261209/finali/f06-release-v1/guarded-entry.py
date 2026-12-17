"""Production entry candidate for the guarded F06 release on the shared R4 registry."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
from types import ModuleType
import winreg

HOME = Path(__file__).parent
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state-v2")
ACTIVATION = r"SOFTWARE\DigitalStarGate\PixInsight\R4\BKL051-F06"
OPERATION = "05664aa9514d4debb235d72284e00693"
NODE = Path("C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe")
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
PINS = {"coordinator-wire.py":"3155c8e48f1f5abc917eb769b7b12b7db1d530b9d18552acf655ba4a1fb9a44e","guarded_release.py":"971084ae6fd07b4dbdac1166788457690abd3ae3a2e87b03dfb15150f49ae01d","authority_bridge.py":"df342fd62a122bd3071b970058b92ea16b50b31f49d60f4bda3e974abbc5b263","custodia.py":"ea39d91efc95f9cab34a2a6f60e94a66144069c1daf1e2bd8a0e33096e82fcfb","authority.cjs":"8e3ea69c8e5c3bdfab29a710f28107d580a7e03f1f6da69d54c25e6d0aae6482","installed-release-policy.cjs":"ed0d9e2e17c99459032c619debea7de611f0004fca6e2fc52de0537ea461e1ac"}
HEX = re.compile(r"[a-f0-9]{64}")


def check(ok, error):
    if not ok:
        raise ValueError(error)


def pinned_source(leaf):
    path = HOME / leaf
    for part in (path,*path.parents):
        check(not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
              "R4_F06_SOURCE_REPARSE")
    before = path.lstat()
    with path.open("rb") as stream:
        actual = os.fstat(stream.fileno())
        raw = stream.read(1_048_577)
        after = os.fstat(stream.fileno())
    fields=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_birthtime_ns","st_nlink","st_file_attributes")
    stable=all(getattr(before,key)==getattr(actual,key)==getattr(after,key) for key in fields)
    check(stat.S_ISREG(actual.st_mode) and stable and actual.st_nlink==1
          and 0 < len(raw)==actual.st_size<=1_048_576 and sha256(raw).hexdigest()==PINS[leaf],
          "R4_F06_SOURCE_PIN")
    return raw


def module(leaf):
    value = ModuleType("r4_f06_" + leaf.removesuffix(".py"))
    value.__file__ = str(HOME / leaf)
    exec(compile(pinned_source(leaf),value.__file__,"exec",dont_inherit=True),vars(value))
    return value


def distinct(pairs):
    result={}
    for key,value in pairs:
        check(key not in result,"R4_F06_ACTIVATION_DUPLICATE")
        result[key]=value
    return result


def decode_activation(raw):
    check(type(raw) is str and 0<len(raw)<=8192,"R4_F06_ACTIVATION_LENGTH")
    value=json.loads(raw,object_pairs_hook=distinct)
    check(type(value) is dict and set(value)=={"protocol","operation","policy","trustSha256"} and
          value["protocol"]=="DSG_R4_BKL051_RELEASE_ACTIVATION_V1" and value["operation"]==OPERATION and
          type(value["trustSha256"]) is str and HEX.fullmatch(value["trustSha256"]),"R4_F06_ACTIVATION_SCOPE")
    ref=value["policy"]
    check(type(ref) is dict and set(ref)=={"path","sha256"} and type(ref["sha256"]) is str and
          HEX.fullmatch(ref["sha256"]) and type(ref["path"]) is str and
          Path(ref["path"]).is_absolute() and Path(ref["path"]).drive.casefold()=="o:",
          "R4_F06_ACTIVATION_POLICY")
    return value


def read_activation():
    # The deployment installs this value through the machine's protected
    # administrative configuration. No alternate source is resolved.
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,ACTIVATION,
                        0,winreg.KEY_QUERY_VALUE|winreg.KEY_WOW64_64KEY) as key:
        raw, value_type = winreg.QueryValueEx(key,"Binding")
    check(value_type==winreg.REG_SZ,"R4_F06_ACTIVATION_REGISTRY_TYPE")
    return decode_activation(raw)


class GuardedRelease:
    def __init__(self, *, activation, release, bridge, custody_module):
        self.release = release
        self.protocol = release.SCHEMA
        self.max_command = release.MAX_COMMAND
        raw = read_descriptor(activation["policy"])
        policy = json.loads(raw,object_pairs_hook=distinct)
        check(type(policy) is dict and type(policy.get("execution")) is dict and
              type(policy["execution"].get("path")) is str,"R4_F06_EXECUTION_POLICY")
        self.execution = Path(policy["execution"]["path"])
        # The checked profile may use slash notation. Both sides exchange the
        # normalized absolute Windows path from the deployment descriptor.
        check(self.execution.drive.casefold()=="o:" and self.execution.is_absolute(),
              "R4_F06_EXECUTION_DRIVE")
        sources={name:dict(path=str(HOME/leaf),sha256=PINS[leaf]) for name,leaf in
                 (("authority","authority.cjs"),("installedPolicy","installed-release-policy.cjs"))}
        self.custody=vars(custody_module)
        self.bridge=bridge.AuthorityBridge(node=NODE,node_pin=NODE_PIN,files=sources,
            descriptor=activation["policy"],trust_pin=activation["trustSha256"],
            execution=self.execution,custody=self.custody)

    def preflight(self):
        expires=self.bridge.invoke("preflight",{"operation":OPERATION})
        if time.time_ns()//1_000_000>=expires:
            raise TimeoutError("R4_BOUND_PREFLIGHT_EXPIRED")

    def on_bind(self,lease,original):
        identity={**original.identity,"creationFiletime":str(original.identity["creationFiletime"])}
        self.live={"operation":lease.record["operation"],"reservation":lease.record["reservation"],
                   "original":identity,"coordinatorPid":lease.record["coordinatorPid"]}
        self.bridge.invoke("bind",self.live)

    def __call__(self,raw,lease,original,live_pid):
        def authorize(command, record, identity):
            return self.bridge.invoke("verify",self.live,command["authority"])

        result=self.release.release_bound(raw,lease,original,live_pid,execution=self.execution,
                                           authorize=authorize,custody=self.custody)
        return {**result,"releaseProtocol":self.protocol}


def read_descriptor(ref):
    path=Path(ref["path"])
    for part in (path,*path.parents):
        check(not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
              "R4_F06_POLICY_REPARSE")
    with path.open("rb") as stream:
        raw=stream.read(65537)
    check(0<len(raw)<=65536 and sha256(raw).hexdigest()==ref["sha256"],"R4_F06_POLICY_PIN")
    return raw


def common_registry_scope(expected_current):
    path = HOME.parent / "coordinator.py"
    for part in (path, *path.parents):
        check(not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
              "R4_F06_COMMON_SOURCE_REPARSE")
    with path.open("rb") as stream:
        raw = stream.read(1_048_577)
    check(0 < len(raw) <= 1_048_576 and sha256(raw).hexdigest() == "93443c1f1d59027acfd75ee9bcd9f898a1812777af6869e561666d15a40e2004",
          "R4_F06_COMMON_SOURCE_PIN")
    value = ModuleType("r4_f06_common")
    value.__file__ = str(path)
    sys.modules[value.__name__] = value
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), vars(value))
        return value.installed_registry_scope(expected_current)
    finally:
        del sys.modules[value.__name__]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--milestone",required=True)
    parser.add_argument("--operation",required=True)
    parser.add_argument("--registry-current-sha256",required=True)
    for name in ("--guardian","--identity-v2","--release-with-custody"):
        parser.add_argument(name,action="store_true",required=True)
    args=parser.parse_args()
    check(os.environ.get("COMPUTERNAME","").casefold()=="dsg-shared" and
          args.milestone=="BKL-051" and args.operation==OPERATION,"R4_F06_SCOPE")
    check(HEX.fullmatch(args.registry_current_sha256), "R4_REGISTRY_BINDING_CURRENT")
    registry_scope = common_registry_scope(args.registry_current_sha256)
    activation=read_activation()
    guardian=module("coordinator-wire.py")
    instance=GuardedRelease(activation=activation,release=module("guarded_release.py"),
                            bridge=module("authority_bridge.py"),custody_module=module("custodia.py"))
    instance.registry_scope = registry_scope
    with guardian.original_caller() as live_pid:
        return guardian.serve_bound("BKL-051",OPERATION,STATE,guardian.scan_pixinsight,
                                    live_pid,guarded=instance)


if __name__=="__main__":
    raise SystemExit(main())
