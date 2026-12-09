"""Check the exact signed plan inputs without starting the launcher."""

import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


COMPILER_PIN='583a479573c40e9a68de878433465ff8f61780381aef6e743c75ad80f00f1094'


def sha(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    raw=Path(path).read_bytes()
    if sha(raw)!=expected:
        raise ValueError(f'Input fingerprint differs: {Path(path).name}')
    return raw


def main(stage,compiler,plan_file,approval_file):
    request=json.load(sys.stdin)
    plan_raw=checked(plan_file,request['planSha256'])
    approval_raw=checked(approval_file,request['approvalSha256'])
    checked(compiler,COMPILER_PIN)
    rebuild=runpy.run_path(str(compiler))['compile_plan']
    if rebuild(stage,Path('O:/BKL051-M51-F06-materiale-20261204/material.json'),request)!=plan_raw:
        raise ValueError('Signed plan differs from its pinned reconstruction')
    from tools.scientific_transients.native_dark_scope import verify_scope_records
    from tools.scientific_transients.native_scoped_budget import LiveScopedNativeBudget

    bootstrap=json.loads(plan_raw)['bootstrapBinding']
    source=checked(stage/'package/bootstrap.py',bootstrap['bootstrapSourceSha256'])
    assignments=[item.value for item in ast.parse(source).body if isinstance(item,ast.Assign) and
                 any(isinstance(target,ast.Name) and target.id=='ENTRY' for target in item.targets)]
    if len(assignments)!=1:
        raise ValueError('Bootstrap entry declaration differs')
    entry=ast.literal_eval(assignments[0]).encode('ascii')
    if sha(entry)!=bootstrap['bootstrapEntrySha256']:
        raise ValueError('Bootstrap entry fingerprint differs')

    result=verify_scope_records(plan_raw,request['planSha256'],approval_raw,request['approvalSha256'],
                                LiveScopedNativeBudget(240))
    return {'scopeState':result['state'],'budgetSeconds':result['budgetSeconds'],
            'bootstrapEntrySha256':sha(entry),'bootstrapEntryBytes':len(entry),
            'nativeStartAuthorized':result['nativeStartAuthorized']}


if __name__=='__main__':
    print(json.dumps(main(*map(lambda arg:Path(arg).resolve(strict=True),sys.argv[1:]))))
