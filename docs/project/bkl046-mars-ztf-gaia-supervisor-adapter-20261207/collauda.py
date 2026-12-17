"""Run the pinned v5 Node fixture against the reusable supervisor adapter."""
from hashlib import sha256
from pathlib import Path
import runpy

ROOT = Path(__file__).parent
SOURCE = ROOT.parent / "BKL046-MARS-ZTF-Gaia-Custodia-NTFS-20261207/collauda.py"
PIN = "5841f65cb2d06b767a025f46795649757716bc95283f2d72ee9963dc69006629"

raw = SOURCE.read_bytes()
if sha256(raw).hexdigest() != PIN:
    raise ValueError("GAIA_BENCH_PIN")
text = raw.decode("utf-8").replace("\r\n", "\n")
beginning = '            validate(raw, cone_ids)'
ending = '            try:\n                with artifact.open("r+b"):'
if text.count(beginning) != 1 or text.count(ending) != 1:
    raise ValueError("GAIA_BENCH_ANCHOR")
left, right = text.index(beginning), text.index(ending)
text = text[:left] + r'''
            def bind_created(observed_slot, role, file_identity):
                require(observed_slot == slot and role == "gaiaObservation", "CREATED_SCOPE")
                expected["file"] = file_identity
                if case == "altered":
                    with artifact.open("r+b") as writer:
                        writer.seek(0)
                        writer.write(b"[")
                        writer.flush()
                        os.fsync(writer.fileno())

            if case == "collision":
                artifact.write_bytes(b"existing")
            if case == "wrong_nonce":
                raw = raw.replace(b'"nonce":"' + b"b"*32 + b'"', b'"nonce":"' + b"a"*32 + b'"')
            receipt = adapter["capture_observation"](
                raw, root=reservation, slot=slot, subject_sha256=SUBJECT, descriptor_sha256=digest(b"fixture"),
                nonce="b"*32, paths=[f"{CATALOG}/gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1,5)],
                cone_ids=cone_ids, owner=owner, safe_path=safe,
                assert_live=lambda _: case != "inactive" and process.poll() is None,
                stat_identity=impl["stat_identity"], bind_created=bind_created)
            capture = receipt["capture"]
''' + text[right:]
text = text.replace('("altered", "DECAM_ARTIFACT_READBACK")',
    '("altered", "DECAM_ARTIFACT_READBACK"), ("altered", "DECAM_ARTIFACT_ATTESTED_IDENTITY"), '
    '("wrong_nonce", "GAIA_SCOPE"), ("inactive", "GAIA_ADMISSION")')
text = text.replace('("ordinary", "foreign", "collision", "altered")',
                    '("ordinary", "foreign", "collision", "altered", "wrong_nonce", "inactive")')
values = {"__name__": "pinned_bench", "__file__": __file__,
          "adapter": runpy.run_path(str(ROOT / "gaia_attestation.py"))}
exec(compile(text, str(SOURCE), "exec"), values)
values["main"]()
