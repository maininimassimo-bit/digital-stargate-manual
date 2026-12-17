import ast
import json
from hashlib import sha256
from pathlib import Path
import re
import sys

source = Path(sys.argv[1]).read_bytes()
tree = ast.parse(source)
helper = next(node for node in tree.body
              if isinstance(node, ast.FunctionDef) and node.name == "parent_failure")
env = {"re": re}
exec(compile(ast.Module(body=[helper], type_ignores=[]), "<parent_failure>", "exec"), env)
diagnose = env["parent_failure"]
known = (b'Traceback (most recent call last):\r\n'
         b'  File "C:\\private sentinel\\collauda-combinata.py", line 156, in parent_main\r\n'
         b'    dont_print_SENTINEL_input()\r\n'
         b'  File "C:\\private sentinel\\controller_fixture.py", line 21, in connect_fixture\r\n'
         b'ValueError: ZTF_FIXTURE_TEST_FAILED\r\n')
unknown = (b'  File "C:\\private sentinel\\password.py", line 33, in unknown\n'
           b'ValueError: password=SENTINEL\n')
assert diagnose(1, known) == (
    f"ZTF_QT_RUN_PARENT_RESULT exit=1 stderrBytes={len(known)} "
    "component=controller_fixture.py:21 code=ZTF_FIXTURE_TEST_FAILED"
)
assert diagnose(32, unknown) == (
    f"ZTF_QT_RUN_PARENT_RESULT exit=32 stderrBytes={len(unknown)} component=unknown:0 code=UNKNOWN"
)
assert diagnose(0, b"") == "ZTF_QT_RUN_PARENT_RESULT exit=0 stderrBytes=0 component=unknown:0 code=UNKNOWN"
print(json.dumps(dict(candidateSha256=sha256(source).hexdigest(),
                      retainsKnownError=True, suppressesPathsAndUnexpectedText=True, tests=3)))