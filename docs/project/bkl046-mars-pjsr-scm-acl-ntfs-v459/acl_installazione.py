"""Bind v431 inventory verification to actual Win32 handles."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
from socket import gethostname


HERE = Path(__file__).parent
LOCATION = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
CONTROL = "DSG-MARS-PJSR-1719-Control"
DEPENDENCIES = {
    "albero_installato": "4f2450095e76a2e6154734eeb4d84e2df8ba3c8cd9402afb83d1c1ff0a8c7ec3",
    "custodia_r4": "35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0",
    "acl_bootstrap": "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5",
    "r4_access": "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(path, digest):
    source = path.read_bytes()
    need(sha256(source).hexdigest() == digest, "PJSR_NATIVE_ACL_DEPENDENCY")
    ns = {"__file__": str(path), "__name__": "pjsr_pinned_dependency"}
    exec(compile(source, str(path), "exec"), ns)
    return ns


def verify_under_handles(root, raw, manifest_pin, config_pin, *, installation, handles, native_descriptor, sid_text):
    root = Path(root)
    need(root.is_absolute() and not root.drive.startswith("\\")
         and root.resolve(strict=True) == root, "PJSR_NATIVE_ACL_ROOT")
    files, directories = installation["manifest_rows"](raw, manifest_pin, config_pin)
    before = installation["inventory"](root, files, directories)
    held = {}
    read_control_data = 0x20001
    with ExitStack() as stack:
        for folder in reversed(root.parents):
            stack.enter_context(handles["hold"](folder, True, 0x81, 3))
        for name in sorted(before, key=lambda value: (value.count("/")+(1 if value else 0), value)):
            path = root / name
            directory = name in directories
            handle, ident = stack.enter_context(handles["hold"](path, directory, read_control_data, 1))
            need(ident == before[name][:3], "PJSR_NATIVE_ACL_INVENTORY_DRIFT")
            held[path] = (handle, ident, directory)

        def describe(path, directory):
            handle, ident, kind = held[path]
            need(kind == directory, "PJSR_NATIVE_ACL_KIND")
            handles["verify_identity"](path, kind, ident, handle)
            return native_descriptor(handle, sid_text)

        installed = installation["verify_installation"](root, raw, manifest_pin, config_pin, describe)
        for path, (_, _, directory) in held.items():
            installation["verify_acl"](describe(path, directory), directory, path == root / installation["OUTPUT"])
        need(installation["inventory"](root, files, directories) == before, "PJSR_NATIVE_ACL_FINAL_DRIFT")
        return installed


def verify_production(root, raw, manifest_pin, config_pin):
    """Call within the protected transition. There is no installer entry point here."""
    root = Path(root)
    valid = root.name == CONTROL or re.fullmatch(CONTROL + r"\.stage-[a-f0-9]{32}", root.name)
    need(gethostname().upper() == "DSG-SHARED" and HERE.resolve() == LOCATION and root.parent == LOCATION.parent
         and valid, "PJSR_NATIVE_ACL_PRODUCTION_SCOPE")
    deps = {name: component(LOCATION / f"{name}.py", pin) for name, pin in DEPENDENCIES.items()}
    return verify_under_handles(root, raw, manifest_pin, config_pin, installation=deps["albero_installato"],
                                handles=deps["custodia_r4"], native_descriptor=deps["acl_bootstrap"]["descriptor"],
                                sid_text=deps["r4_access"]["sid_text"])

