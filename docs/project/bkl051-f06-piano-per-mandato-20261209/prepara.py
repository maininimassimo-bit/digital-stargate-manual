"""Compile the M51 plan against the pinned Python source inventory."""

import ast
import hashlib
import json
from pathlib import Path
import sys
import types


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, expected):
    raw=Path(path).read_bytes()
    if sha(raw)!=expected:
        raise ValueError(f'Candidate file differs: {Path(path).name}')
    return raw


def compile_plan(stage, material_file, request):
    subject=json.loads(checked(stage/'review-subject.json',request['subjectSha256']))
    package=stage/'package'
    binding=subject['bootstrapBinding']
    boot_raw=checked(package/'bootstrap-manifest.json',binding['bootstrapManifestSha256'])
    boot=json.loads(boot_raw)
    if (Path(boot['pythonExecutable'])!=Path(sys.executable) or boot['pythonVersion']!=sys.version or
            Path(boot['loaderPath'])!=package/'loader.py' or Path(boot['sourcesManifestPath'])!=package/'sources.json'):
        raise ValueError('Bootstrap runtime or staged path differs')
    checked(sys.executable,binding['pythonExecutableSha256'])
    loader_path=package/'loader.py'
    loader_raw=checked(loader_path,binding['loaderSha256'])
    source_raw=checked(package/'sources.json',binding['sourcesManifestSha256'])
    bootstrap_path=package/'bootstrap.py'
    bootstrap_raw=checked(bootstrap_path,binding['bootstrapSourceSha256'])
    module=types.ModuleType('_dsg_f06_plan_loader')
    exec(compile(loader_raw,str(loader_path),'exec'),module.__dict__)
    loader=module.VerifiedSources(source_raw,binding['sourcesManifestSha256']).install()
    loader.assert_intact()
    from tools.pixinsight.local_pilot.broker import encode
    from tools.scientific_transients.calibration_pair_contract import PREPARATION_PROTOCOL
    from tools.scientific_transients.native_dark_operator_adapter import material_from_plan
    from tools.scientific_transients.review_subject import review_subject

    entry=ast.parse(loader.sources[boot['entryModule']][1])
    declarations={node.targets[0].id:node.value.args[0].value for node in entry.body
                  if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name)
                  and node.targets[0].id in {'MATERIAL','REVIEWED_LAUNCHER'}}
    if (review_subject(binding,json.loads(declarations['REVIEWED_LAUNCHER']))!=request['subjectSha256'] or
            json.loads(declarations['REVIEWED_LAUNCHER'])!=subject['launcherMembersSha256']):
        raise ValueError('Parent review binding differs')
    material=json.loads(checked(material_file,'c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120'))
    plan=dict(material,protocol=PREPARATION_PROTOCOL)
    projected=material_from_plan(plan,allow_observed_calibration=True,allow_calibration_pairs=True)
    if encode(projected)!=declarations['MATERIAL'] or plan['maxRuntimeSeconds']!=240:
        raise ValueError('M51 material or duration differs')
    sources={name:{'path':path.as_posix(),'sha256':digest,'byteLength':len(raw)}
             for name,(path,raw,digest,_) in loader.sources.items()}
    for name,file,raw in (('_dsg_pinned_source_loader',loader_path,loader_raw),
                          ('_dsg_verified_bootstrap',bootstrap_path,bootstrap_raw)):
        if name in sources:
            raise ValueError('Duplicate bootstrap source')
        sources[name]={'path':file.as_posix(),'sha256':sha(raw),'byteLength':len(raw)}
    if len(sources)!=127:
        raise ValueError('Unexpected Python source inventory')
    reports={}
    for role,record in request['reviews'].items():
        file=Path(record['path']).resolve(strict=True)
        raw=checked(file,record['sha256'])
        if len(raw)!=record['byteLength']:
            raise ValueError(f'Review length differs: {role}')
        reports[role]=dict(record,path=file.as_posix())
    if set(reports)!={'ARB','RQ'} or reports['ARB']['path'].casefold()==reports['RQ']['path'].casefold():
        raise ValueError('Review paths differ from expected layout')
    loader.assert_intact()
    return encode(dict(plan,bootstrapBinding=binding,loadedSourcesSha256=sha(encode(sources)),reviewReports=reports))


if __name__=='__main__':
    stage,material=map(Path,sys.argv[1:])
    sys.stdout.buffer.write(compile_plan(stage.resolve(strict=True),material,json.load(sys.stdin)))
