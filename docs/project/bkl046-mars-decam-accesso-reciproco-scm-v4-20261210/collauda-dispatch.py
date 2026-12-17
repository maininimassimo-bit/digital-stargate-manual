from pathlib import Path
import json

source = Path(__file__).with_name("dispatcher.py").read_text()
assert source.index('scoped = control["verify"]') < source.index('reciprocal["grant_observer"]')
assert source.index('reciprocal["grant_observer"]') < source.index('result = operation["serve"]')
compile(source, "dispatcher.py", "exec")
print(json.dumps({"candidateCompiles": True, "verifiedRequestBeforeGrant": True,
                  "grantBeforeBroker": True, "check": "source order only"}, indent=2))
