from hashlib import sha256
from pathlib import Path
import io
import json
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

PACKAGE = "4133d6873d3613913382d65bda1389aac4234ad701a57d42f06884cf278cc77a"
PLUGIN = "a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a"
WHEEL = "761c3deae00b22ac697081cdae1383bb90659dd0d79387a09cf5bdbb22b17064"
LIBRARY = "0e2e6a2768616cac5e30cef0a31507a05915e56bdaaa88dbb96a1e4be8a67a57"


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Different SHA-256: {path.name}")
    return data


def package_plugin(raw, path):
    if not raw.startswith(b"!<arch>\n"):
        raise ValueError("Invalid archive")
    position = 8
    while position + 60 <= len(raw):
        header = raw[position:position + 60]
        size = int(header[48:58])
        start = position + 60
        if start + size > len(raw) or header[-2:] != b"\x60\n":
            raise ValueError("Invalid member")
        if header[:16].strip() == b"data.tar.xz":
            with tarfile.open(fileobj=io.BytesIO(raw[start:start + size]), mode="r:xz") as tar:
                return tar.extractfile(
                    path
                ).read()
        position = start + size + size % 2
    raise ValueError("data.tar.xz absent")



class Elf:
    def __init__(self, binary):
        if binary[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<H", binary, 18)[0] != 62:
            raise ValueError("Expected ELF64 x86-64")
        self.binary = binary
        offset = struct.unpack_from("<Q", binary, 40)[0]
        stride, count, names = struct.unpack_from("<HHH", binary, 58)
        if stride != 64:
            raise ValueError("Unexpected section header size")
        headers = [struct.unpack_from("<IIQQQQIIQQ", binary, offset + i * stride) for i in range(count)]
        names_data = self.section_data(headers[names])
        self.sections = {self.string(names_data, row[0]): row for row in headers}
        self.string_table = self.section_data(self.sections[".dynstr"])
        self.symbols = [
            (self.string(self.string_table, name), address, size)
            for name, _, _, _, address, size in
            struct.iter_unpack("<IBBHQQ", self.section_data(self.sections[".dynsym"]))
        ]

    @staticmethod
    def string(data, offset):
        return data[offset:data.index(b"\0", offset)].decode()

    def section_data(self, section):
        return self.binary[section[4]:section[4] + section[5]]

    def code(self, address, size):
        for row in self.sections.values():
            if row[2] & 4 and row[3] <= address and address + size <= row[3] + row[5]:
                start = row[4] + address - row[3]
                return self.binary[start:start + size]
        raise ValueError(f"No executable section at {address:#x}")

    def needed(self):
        return [
            self.string(self.string_table, value)
            for tag, value in struct.iter_unpack("<QQ", self.section_data(self.sections[".dynamic"]))
            if tag == 1
        ]

    def imports(self):
        return {
            offset: self.symbols[info >> 32][0]
            for offset, info, _ in struct.iter_unpack("<QQq", self.section_data(self.sections[".rela.plt"]))
        }


def extract_evidence(directory, prior_report, scratch):
    sys.path.insert(0, scratch)
    import capstone

    package = pinned(directory / "cpl-plugin-muse.deb", PACKAGE)
    plug = package_plugin(package, "./usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost.so")
    lib = package_plugin(package, "./usr/lib/x86_64-linux-gnu/muse-2.8.7/libmuse.so.43.2.2")
    if sha256(plug).hexdigest() != PLUGIN or sha256(lib).hexdigest() != LIBRARY:
        raise ValueError("Different binaries")
    plugin, library = Elf(plug), Elf(lib)
    if "libmuse.so.43" not in plugin.needed():
        raise ValueError("MUSE dependency absent")

    engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    imports = library.imports()

    def decode(address, size):
        result = []
        for instruction in engine.disasm(library.code(address, size), address):
            row = dict(address=hex(instruction.address), bytes=instruction.bytes.hex(),
                       opcode=instruction.mnemonic, operands=instruction.op_str)
            if instruction.bytes[0] == 0xE8:
                target = int(instruction.op_str, 16)
                stub = library.code(target, 6)
                if stub[:2] == b"\xff\x25":
                    slot = target + 6 + struct.unpack_from("<i", stub, 2)[0]
                    if slot in imports:
                        row["import"] = imports[slot]
            result.append(row)
        return result

    _, grid, length = next(row for row in library.symbols if row[0] == "muse_pixgrid_create")
    grid_code = decode(grid, length)
    allocator_entry = next(row for row in grid_code if row["address"] == "0x64719")
    if allocator_entry["opcode"] != "call":
        raise ValueError("Expected call to internal grid constructor")
    constructor = decode(int(allocator_entry["operands"], 16), 0x8f)
    proof = [
        ("0x63d42", "mov", "r14, rsi"),
        ("0x63d4c", "mov", "r13, rdx"),
        ("0x63d51", "mov", "r12, rdi"),
        ("0x63d62", "mov", "rdi, r12"),
        ("0x63d65", "mov", "esi, 8"),
        ("0x63d6a", "imul", "rdi, r14"),
        ("0x63d7d", "imul", "rdi, r13"),
        ("0x63d81", "call", "0x20a50"),
        ("0x63d92", "mov", "qword ptr [rbx], rax"),
    ]
    rows = {row["address"]: row for row in constructor}
    for address, opcode, operands in proof:
        if (rows[address]["opcode"], rows[address]["operands"]) != (opcode, operands):
            raise ValueError(f"Different allocator instruction at {address}")
    if rows["0x63d81"].get("import") != "cpl_calloc":
        raise ValueError("Allocator symbol differs")
    prior_sha = "31fd7bd969b5c601a8c25029dc446c79bcb3b317e0284ff01b814771c0e77b91"
    prior = json.loads(pinned(prior_report, prior_sha))
    poses = []
    for pose in prior["poses"]:
        voxels = pose["voxels"]
        expected = pose["stagedPixelTablePayloadBytes"] + voxels * (12 + 8)
        chosen, = [case for case in pose["assumedGridIndexScenarios"] if case["indexBytes"] == 8]
        if chosen["scenarioExplicitAllocatedPayloadBytes"] != expected:
            raise ValueError("Prior allocation scenario differs")
        poses.append({
            "historicalExposure": pose["stage"],
            "historicalDimensions": pose["historicalDimensions"],
            "gridBytes": voxels * 8,
            "explicitPayloadBytes": expected,
            "explicitPayloadGiB": expected / 2**30,
            "aboveConfiguredGuestRamGiB": (expected - (7680 << 20)) / 2**30,
        })
    print(json.dumps({
        "schema": "BKL046_A826_DEBIAN_PIXEL_GRID_ABI_V1",
        "pluginDependencies": plugin.needed(), "packageSha256": PACKAGE,
        "pluginSha256": PLUGIN, "librarySha256": LIBRARY, "wheelSha256": WHEEL,
        "priorReportSha256": prior_sha, "caller": allocator_entry,
        "allocationInstructions": [rows[address] for address, _, _ in proof],
        "compiledIndexBytes": 8, "historicalGeometryCases": poses,
        "liveMappedLibraryRead": False, "measuredLiveRss": False,
        "scientificClosure": False,
    }, indent=2))

def main():
    directory = Path(sys.argv[1])
    prior_report = Path(sys.argv[2])
    if len(sys.argv) == 4:
        extract_evidence(directory, prior_report, sys.argv[3])
        return
    wheel = pinned(directory / "capstone-5.0.6-py3-none-win_amd64.whl", WHEEL)
    with tempfile.TemporaryDirectory(prefix="a826-disassembly-") as scratch:
        with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
            archive.extractall(scratch)
        subprocess.run([sys.executable, "-I", "-S", "-B", __file__, str(directory), str(prior_report), scratch], check=True)


if __name__ == "__main__":
    main()

