import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


REPO = "ASCOMInitiative/ASCOMPlatform"
COMMIT = "c5da65c2b857cc921ab9136a15d6b4a84eb75e61"
ASSEMBLY_REPORT = "27e561168e8ee8aa517e09b3b5f4f74976381acebc4b0ba1508c820c0b673c40"
INSTALLER = "307b8e32699bc75f12bcaa52f79ea2edcd245ee40066f0271ae47ace8411fea0"


def gh(endpoint):
    return json.loads(subprocess.check_output(["gh","api",endpoint],timeout=30))


def remote(path):
    item = gh(f"repos/{REPO}/contents/{path}?ref={COMMIT}")
    content = base64.b64decode(item["content"])
    git = hashlib.sha1(f"blob {len(content)}\0".encode()+content).hexdigest()
    assert (item["path"],item["size"],item["sha"]) == (path,len(content),git)
    return dict(path=path,gitBlob=git,sha256=hashlib.sha256(content).hexdigest()),content.decode("utf-8-sig")


def main():
    report_path, installer_path, output = map(Path,sys.argv[1:])
    report = report_path.read_bytes()
    assert hashlib.sha256(report).hexdigest() == ASSEMBLY_REPORT
    with installer_path.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest() == INSTALLER
    release = gh(f"repos/{REPO}/releases/tags/v7.1.3")
    asset, = [a for a in release["assets"] if a["name"] == "ASCOMPlatform713.4851.exe"]
    assert asset["size"] == installer_path.stat().st_size and asset["digest"] == "sha256:"+INSTALLER
    assert gh(f"repos/{REPO}/commits/v7.1.3")["sha"] == COMMIT
    files = [
        "Installer/EnableDotNet35.cmd",
        "Installer/PlatformInstaller.mia",
        "ASCOM.DeviceInterface/ASCOM.DeviceInterface.csproj",
        "ASCOM.DeviceInterface/Properties/AssemblyInfo.cs",
        "ASCOM.Utilities/ASCOM.Utilities/ASCOM.Utilities.csproj",
        "ASCOM.Utilities/ASCOM.Utilities/Properties/AssemblyInfo.cs",
        "ASCOM.Exceptions/ASCOM.Exceptions.csproj",
        "ASCOM.Exceptions/Properties/AssemblyInfo.cs",
    ]
    loaded = [remote(path) for path in files]
    pins = [pin for pin,text in loaded]
    dism, installer, interfaces, interface_version, utilities, utilities_version, exceptions, exception_version = [
        text for pin,text in loaded
    ]
    dism_command, = [line.strip() for line in dism.splitlines() if line.strip().lower().startswith("dism ")]
    assert dism_command.casefold() == "dism /online /enable-feature /featurename:netfx3 /all /norestart"
    assert "$SUPPORTDIR$\\EnableDotNet35.cmd" in installer
    assert "Registering 64bit ASCOM.Deviceinterfaces.dll for COM (CLR2)" in installer
    assert "\\net35\\ASCOM.DeviceInterfaces.dll" in installer and "\\net481\\ASCOM.DeviceInterfaces.dll" in installer
    assert "<AssemblyName>ASCOM.DeviceInterfaces</AssemblyName>" in interfaces
    assert re.search(r"<TargetFrameworks>net35;",interfaces) and re.search(r"<TargetFrameworks>net35;",exceptions)
    assert "<TargetFrameworkVersion>v3.5</TargetFrameworkVersion>" in utilities
    v = [set(re.findall(r'AssemblyVersion\("([0-9.]+)"\)',s)) for s in (
        interface_version,utilities_version,exception_version)]
    assert v == [{"6.0.0.0"},{"6.0.0.0"},{"6.0.0"}]
    expected = {"mscorlib":"2.0.0.0","System.Windows.Forms":"2.0.0.0",
                "ASCOM.DeviceInterfaces":"6.0.0.0","ASCOM.Utilities":"6.0.0.0","ASCOM.Exceptions":"6.0.0.0"}
    assemblies = json.loads(report)["assemblies"]
    assert len(assemblies) == 3
    for a in assemblies:
        refs = {r["name"]:r["version"] for r in a["references"]}
        assert all(refs.get(name)==version for name,version in expected.items())
    data = dict(schema="BKL051_ASCOM_CLR2_SOURCE_RECONCILIATION_V1",
                upstreamCommit=COMMIT, installerGitHubAssetId=asset["id"], installerSha256=INSTALLER,
                sourcePins=pins, ascomSetupSourceEnablesNetFx3WithoutRestart=dism_command,
                installerSourceRegistersX64Clr2DeviceInterface=True,
                qhyAssemblyReportSha256=ASSEMBLY_REPORT, qhyConnectorVariants=len(assemblies),
                qhySelectedReferences=expected, ascomTargetBuildsIncludeNet35=True,
                installedAssemblyIdentityVerified=False, actualComActivationVerified=False,
                cameraAcquisitionPerformed=False, admissionRequested=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data,f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
