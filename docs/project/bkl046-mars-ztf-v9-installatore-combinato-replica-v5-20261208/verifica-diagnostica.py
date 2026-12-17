import ast
import json
from pathlib import Path
import re
import sys

source = Path(sys.argv[1]).read_bytes()
ast_tree = ast.parse(source)
helper = next(node for node in ast_tree.body
              if isinstance(node, ast.FunctionDef) and node.name == "parent_failure")
env = {"re": re}
exec(compile(ast.Module(body=[helper], type_ignores=[]), "<parent_failure>", "exec"), env)
diagnose = env["parent_failure"]
header = b"Traceback (most recent call last):\r\n"
parent = b'  File "C:\\private sentinel\\collauda-combinata.py", line 156, in parent_main\r\n'
qt = b'  File "C:\\private sentinel\\testimone-qt.py", line 8, in child\r\n'
known = header + parent + b'    dont_print_SENTINEL_input()\r\nValueError: ZTF_QT_RUN_WINDOW\r\n'
unknown = header + parent + b"ValueError: ZTF_FAKE_SYNTHETIC_SENTINEL\n"
chain = known + b"\nDuring handling of the above exception, another exception occurred:\n\n" + header + qt + b"OSError: [WinError 5] SENTINEL denied\n"
missing = header + qt + b"KeyError: 'PATH'\n"
cases = (
    (known, "collauda-combinata.py:156", "ZTF_QT_RUN_WINDOW"),
    (unknown, "unknown:0", "UNKNOWN"),
    (chain, "testimone-qt.py:8", "WINERROR_5"),
    (missing, "testimone-qt.py:8", "MISSING_PATH"),
    (b"ValueError: ZTF_QT_RUN_WINDOW\n", "unknown:0", "UNKNOWN"),
    (b"", "unknown:0", "UNKNOWN"),
)
for raw, component, code in cases:
    assert diagnose(1, raw) == (
        f"ZTF_QT_RUN_PARENT_RESULT exit=1 stderrBytes={len(raw)} component={component} code={code}"
    )
print(json.dumps(dict(cases=len(cases), rawTextEmitted=False, nominalProcessStarted=False)))