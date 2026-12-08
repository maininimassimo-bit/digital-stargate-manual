"""Compose the reviewed baseline plus the candidate release changes."""
from hashlib import sha256
from pathlib import Path
import sys

BASELINE = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError("BASELINE_CHANGED")
    return source.replace(old, new)


def main(baseline, output):
    raw = Path(baseline).read_bytes()
    if sha256(raw).hexdigest() != BASELINE:
        raise ValueError("BASELINE_HASH")
    source = raw.decode("utf-8").replace("\r\n", "\n")
    helper = Path(__file__).with_name("release_custody.py").read_text(encoding="utf-8")
    source = replace(source, "def write_new(path, value):", helper + "\n\ndef write_new(path, value):")
    source = replace(source,
        "def __init__(self, milestone, operation, state=STATE, scanner=scan_pixinsight):",
        "def __init__(self, milestone, operation, state=STATE, scanner=scan_pixinsight, *, checked_release=False):")
    source = replace(source, "        self.claimed = False\n\n    def acquire", """        self.claimed = False
        self.release_records = ReleaseRecords(self.state, self.record['reservation']) if checked_release else None

    def write_record(self, name, value):
        if self.release_records is None:
            write_new(self.state / name, value)
        else:
            self.release_records.write(name, value)

    def acquire""")
    source = replace(source, "write_new(self.state / 'active.json', self.record)",
                     "self.write_record('active.json', self.record)")
    source = replace(source, "write_new(self.state / (self.record['reservation'] + '-acquired.json'), self.record)",
                     "self.write_record(self.record['reservation'] + '-acquired.json', self.record)")
    source = replace(source, """        current = json.loads((self.state / 'active.json').read_text(encoding='utf-8'))
        if current != self.record:
            raise RuntimeError('RESERVATION_CHANGED')
        write_new(self.state / (self.record['reservation'] + '-released.json'),
                  dict(self.record, parentExitCode=returncode, releasedUTC=datetime.now(timezone.utc).isoformat()))
        (self.state / 'active.json').unlink()""", """        receipt = dict(self.record, parentExitCode=returncode, releasedUTC=datetime.now(timezone.utc).isoformat())
        if self.release_records is None:
            current = json.loads((self.state / 'active.json').read_text(encoding='utf-8'))
            if current != self.record:
                raise RuntimeError('RESERVATION_CHANGED')
            write_new(self.state / (self.record['reservation'] + '-released.json'), receipt)
            (self.state / 'active.json').unlink()
        else:
            self.release_records.release(receipt, write_new)""")
    source = replace(source, "lease = Lease(milestone, operation, state, scanner).acquire()",
                     "lease = Lease(milestone, operation, state, scanner, checked_release=True).acquire()")
    source = replace(source, "write_new(lease.state / (lease.record['reservation'] + '-original.json'), original.identity)",
                     "lease.write_record(lease.record['reservation'] + '-original.json', original.identity)")
    compile(source, str(output), 'exec')
    with Path(output).open('xb') as stream:
        stream.write(source.encode("utf-8"))


if __name__ == "__main__":
    main(*sys.argv[1:])
