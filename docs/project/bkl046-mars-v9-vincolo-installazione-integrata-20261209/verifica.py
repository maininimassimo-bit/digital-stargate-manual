"""Exercise the same candidate plan in the installer and the Python runtime."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NODE = Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\node\bin\node.exe')


def checked(path, expected):
    assert sha256(path.read_bytes()).hexdigest() == expected, str(path)
    return runpy.run_path(str(path))


def main():
    updated = checked(ROOT / 'BKL046-MARS-V9-Pacchetto-Sonda-Integrata-20261209' / 'prepara.py',
                      '3a31305f377712d30c4c6624f60905ecab53b2bfb221232abfcd09cfc274056f')
    prior = checked(ROOT / 'BKL046-MARS-V9-Ingresso-R4-Correzione-20261209' / 'collaudo.py',
                    '3347f6950612e37afe573c6402ecd0f20624a64b53a014e6f128c952435c9979')
    assert sha256(NODE.read_bytes()).hexdigest() == 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'
    proposal = ROOT / 'BKL046-MARS-V9-Controller-CURRENT-R4-20261209' / 'fixture' / 'proposal.json'
    with TemporaryDirectory(prefix='mars-install-', dir=HERE) as name:
        base = Path(name)
        stage = base / 'updated'
        pin = updated['build'](stage)
        prior['build_stage'](base / 'prior')
        line = subprocess.check_output([str(NODE), str(HERE / 'collauda.cjs'), str(stage),
                                        str(base / 'prior'), str(proposal), name])
        report = json.loads(line)
        assert report['manifestSha256'] == pin
        loader = runpy.run_path(str(stage / 'carica_scm.py'))
        with loader['open_package'](stage, pin, expose_guard=True) as (count, confirm):
            from dispatcher_sonda import parse_service_plan
            from ingresso_interattivo import parse_plan, ROLE_KEYS
            service = parse_service_plan((base / 'service.json').read_bytes())
            interactive = parse_plan((base / 'interactive.json').read_bytes(), service['interactivePlanSha256'],
                                     'ZTF_ORIENTATION_INTERACTIVE_PLAN_V2', ROLE_KEYS)
            assert sha256(b64decode(interactive['r4Proposal'], validate=True)).hexdigest() == interactive['r4ProposalSha256']
            subject = json.loads(b64decode(service['configuration']['subjectRaw'], validate=True))
            assert subject['launcherSha256'] == pin and count == 59 and confirm()
        report.update(pythonReadback=True, packageMembers=count, admissionRequested=False, pixInsightStarted=False)
        return report


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
