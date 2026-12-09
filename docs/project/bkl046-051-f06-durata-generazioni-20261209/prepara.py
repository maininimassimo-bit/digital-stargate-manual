"""Freeze new R4 custody and the exact M51 budget controls into one F06 subject."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = Path(r'O:\BKL051-F06-Padre-Generazioni-R4-20261209')
PARENT_BASE = Path(r'O:\BKL051-F06-Padre-Custodia-Fisica-20261209')
DELTA = HERE.parent / 'BKL051-F06-PREPARE-Durata-Intera-20261209'
TARGET = Path(r'O:\BKL051-F06-Durata-Generazioni-R4-20261209')
PARENT = 'tools.scientific_transients._calibration_pair_operator_entry'
BUDGET_PINS = {
    'operator-sequence.cjs': '684e78a9dfacd0ff3b760df100bf04b90e7d379749f4d62f2488701bcccc1e46',
    'run-entry.cjs': '3097d6901a20e482d4a0867bf1c485f89bd66570735f53e6c01c77def0c0351d',
}


def hash_bytes(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def exact(path, digest):
    data = path.read_bytes()
    if hash_bytes(data) != digest:
        raise ValueError(f'Pin differs: {path.name}')
    return data


def write(relative, data):
    destination = TARGET / relative
    destination.parent.mkdir(exist_ok=True, parents=True)
    with destination.open('xb') as stream:
        stream.write(data)


def declaration(code):
    matches = [
        row.value for row in ast.parse(code).body
        if isinstance(row, ast.Assign) and len(row.targets) == 1
        and isinstance(row.targets[0], ast.Name) and row.targets[0].id == 'REVIEWED_LAUNCHER'
    ]
    if len(matches) != 1 or not isinstance(matches[0], ast.Call) or len(matches[0].args) != 1:
        raise ValueError('Expected one embedded launcher declaration')
    return ast.literal_eval(matches[0].args[0])


def main():
    if TARGET.exists():
        raise ValueError('Frozen target already exists')
    subject = json.loads(exact(BASE / 'review-subject.json',
                               '614c15e7d5e08e5b5b41cfe7f064e5aa61e32356608e989495867fb6f326a925'))
    binding = subject['bootstrapBinding']
    sources = json.loads(exact(BASE / 'package/sources.json', binding['sourcesManifestSha256']))
    boot = json.loads(exact(BASE / 'package/bootstrap-manifest.json', binding['bootstrapManifestSha256']))
    assert Path(sources['root']) == BASE / 'package' and len(sources['modules']) == 125
    members = subject['launcherMembersSha256']
    assert len(members) == 23
    original = exact(PARENT_BASE / 'launcher/launcher-manifest.json',
                     '542796787a5465baa0c7f1a97aa886b302c973203f03a0f628aecca04ef1314e')
    assert all(leaf in members for leaf in BUDGET_PINS)
    for leaf, pin in members.items():
        data = (exact(DELTA / leaf, BUDGET_PINS[leaf]) if leaf in BUDGET_PINS
                else exact(BASE / 'launcher' / leaf, pin))
        write(Path('launcher') / leaf, data)
    members.update(BUDGET_PINS)
    member_bytes = encode(members)
    write('launcher/launcher-manifest.json', member_bytes)
    changed = []
    for row in sources['modules']:
        leaf = Path(row['path'])
        assert not leaf.is_absolute() and '..' not in leaf.parts
        data = exact(BASE / 'package' / leaf, row['sha256'])
        assert len(data) == row['byteLength']
        if row['name'] == PARENT:
            assert declaration(data) == original
            before = b'REVIEWED_LAUNCHER = decode(' + repr(original).encode('ascii') + b')'
            after = b'REVIEWED_LAUNCHER = decode(' + repr(member_bytes).encode('ascii') + b')'
            assert data.count(before) == 1
            data = data.replace(before, after)
            assert declaration(data) == member_bytes and data.count(after) == 1
            row.update(sha256=hash_bytes(data), byteLength=len(data))
            changed.append(leaf.as_posix())
        write(Path('package') / leaf, data)
    assert len(changed) == 1
    for name, field in [('bootstrap.py','bootstrapSha256'), ('loader.py','loaderSha256')]:
        write('package/' + name, exact(BASE / 'package' / name, boot[field]))
    package = TARGET / 'package'
    sources['root'] = str(package)
    index = encode(sources)
    boot.update(loaderPath=str(package / 'loader.py'), sourcesManifestPath=str(package / 'sources.json'),
                sourcesManifestSha256=hash_bytes(index))
    manifest = encode(boot)
    binding.update(sourcesManifestSha256=hash_bytes(index), bootstrapManifestSha256=hash_bytes(manifest))
    subject_raw = encode(subject)
    write('package/sources.json', index)
    write('package/bootstrap-manifest.json', manifest)
    write('review-subject.json', subject_raw)

    loaded = runpy.run_path(str(package / 'loader.py'))['VerifiedSources'](index, hash_bytes(index))
    loaded.install()
    loaded.assert_intact()
    from tools.scientific_transients.review_subject import review_subject
    assert review_subject(binding, json.loads(declaration(loaded.sources[PARENT][1]))) == hash_bytes(subject_raw)
    print(json.dumps({'pythonModules': len(sources['modules']), 'launcherMembers': len(members),
                      'pythonAndNodeDeclaredSameLauncher': True, 'modifiedPython': changed,
                      'modifiedNode': list(BUDGET_PINS), 'subjectSha256': hash_bytes(subject_raw),
                      'admissionRequested': False, 'nativeEntryInvoked': False}, sort_keys=True))


if __name__ == '__main__':
    main()
