from hashlib import sha256
from pathlib import Path
here=Path(__file__).parent
before=here.parent/"BKL046-MARS-DECam-Gaia-parent-R4-v1"
old="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
new="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
pins={
    "original_parent.py":"762988040211010a3a6f9794a0123d734fe67d2d4d8207da28720b90566bc7bf",
    "r4-fixture.py":"3b7becf2dab1802484a6dfd6bcb362f19ae89969f38adf1b3e8a2f0e6aacdd90",
    "guardian.py":"7e30b71581360e5f8be26db89d039ceda0d415e0f63d02810aa8f96b7dd9a263",
}
for name,pin in pins.items():
    raw=(before/name).read_bytes()
    assert sha256(raw).hexdigest()==pin and raw.count(old.encode())==1
    revised=raw.replace(old.encode(),new.encode())
    if name=="guardian.py":
        assert revised.count(pins["r4-fixture.py"].encode())==1
        revised=revised.replace(pins["r4-fixture.py"].encode(),sha256((here/"r4-fixture.py").read_bytes()).hexdigest().encode())
    with (here/name).open("xb") as f:
        f.write(revised)