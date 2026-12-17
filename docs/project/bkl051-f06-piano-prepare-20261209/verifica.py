"""Read the installed candidate and build a non-dispatchable PREPARE draft."""

import ast
import hashlib
import json
import stat
import sys
import types
from pathlib import Path


MATERIAL_PIN = 'c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120'
SUBJECT_PIN = '8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, expected):
    raw = Path(path).read_bytes()
    if sha(raw) != expected:
        raise ValueError(f'Impronta difforme: {path}')
    return raw


def pin(row):
    path = Path(row['path'])
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if stream.tell() != row['byteLength'] or digest != row['sha256']:
            raise ValueError(f'File difforme: {path}')


def read_identity(row):
    path = Path(row['path'])
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (info.st_dev, info.st_ino, info.st_birthtime_ns)
            != (row['device'], row['inode'], row['creationNs'])):
        raise ValueError(f'Identità directory difforme: {path}')
    return path


def main(candidate, material_path):
    subject = json.loads(read(candidate / 'review-subject.json', SUBJECT_PIN))
    boot = subject['bootstrapBinding']
    package = candidate / 'package'
    manifest = json.loads(read(package / 'bootstrap-manifest.json', boot['bootstrapManifestSha256']))
    loader_path = package / 'loader.py'
    loader_bytes = read(loader_path, boot['loaderSha256'])
    source_bytes = read(package / 'sources.json', boot['sourcesManifestSha256'])
    read(package / 'bootstrap.py', boot['bootstrapSourceSha256'])
    if Path(sys.executable) != Path(boot['pythonExecutable']) or sys.version != boot['expectedPythonVersion']:
        raise ValueError('Runtime Python difforme')
    read(sys.executable, boot['pythonExecutableSha256'])
    module = types.ModuleType('_dsg_f06_draft_loader')
    exec(compile(loader_bytes, str(loader_path), 'exec'), module.__dict__)
    loader = module.VerifiedSources(source_bytes, boot['sourcesManifestSha256']).install()
    loader.assert_intact()

    from tools.pixinsight.local_pilot.broker import ProtocolError, encode
    from tools.scientific_transients.calibration_pair_contract import PREPARATION_PROTOCOL
    from tools.scientific_transients.native_dark_operator_adapter import material_from_plan
    from tools.scientific_transients.native_dark_scope import verify_scope_records
    from tools.scientific_transients.native_scoped_budget import LiveScopedNativeBudget

    material = json.loads(read(material_path, MATERIAL_PIN))
    entry_tree = ast.parse(loader.sources[manifest['entryModule']][1])
    entry_material = next(node.value.args[0].value for node in entry_tree.body
                          if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                          and node.targets[0].id == 'MATERIAL')
    proposed_fields = dict(material, protocol=PREPARATION_PROTOCOL)
    projected = material_from_plan(proposed_fields, allow_observed_calibration=True,
                                   allow_calibration_pairs=True)
    if encode(projected) != entry_material or projected != material:
        raise ValueError('Materiale diverso da quello fissato nel padre Python')

    storage = material['f06Storage']
    rows = [material[key] for key in ('snapshot', 'calibrationEnvelope', 'calibrationEnvelopeGate',
                                    'calibrationContract', 'calibrationPairDesign', 'executable')]
    rows.extend(material['nativeLibraries'])
    rows.append(storage['custody'])
    custody = json.loads(read(storage['custody']['path'], storage['custody']['sha256']))
    input_dir = read_identity(custody['vmCopyDirectory'])
    output_dir = read_identity(storage['outputPin'])
    copies = custody['copies']
    if [row['inputRef'] for row in copies] != [f'CAL-{i:03d}' for i in range(10, 20)]:
        raise ValueError('Serie M51 difforme')
    if len({Path(row['path']) for row in copies}) != 10 or any(Path(row['path']).parent != input_dir for row in copies):
        raise ValueError('Percorsi dei flat difformi')
    for row in rows + copies:
        pin(row)
    if read_identity(custody['vmCopyDirectory']) != input_dir or read_identity(storage['outputPin']) != output_dir:
        raise ValueError('Directory cambiate durante la rilettura')
    if next(output_dir.iterdir(), None) is not None:
        raise ValueError('Directory di output occupata')
    loader.assert_intact()

    draft = encode(proposed_fields)
    try:
        verify_scope_records(draft, sha(draft), b'{}', sha(b'{}'),
                             LiveScopedNativeBudget(material['maxRuntimeSeconds']))
    except ProtocolError as error:
        if str(error) != 'TRANSIENT_FIELDS':
            raise
        refusal = str(error)
    else:
        raise ValueError('La bozza è stata accettata come piano completo')

    return {
        'status': 'UNSIGNED_NON_DISPATCHABLE_PREPARE_DRAFT',
        'draftFields': proposed_fields,
        'missingPlanFields': ['bootstrapBinding', 'loadedSourcesSha256', 'reviewReports'],
        'requiresSeparateVerifiedAuthority': True,
        'technicalReferenceSubjectSha256': SUBJECT_PIN,
        'verifiedPinnedResources': len(rows),
        'verifiedLoadedSourcePins': len(loader.sources),
        'verifiedFlatCount': len(copies),
        'verifiedFlatBytes': sum(row['byteLength'] for row in copies),
        'outputEmpty': True,
        'productionScopeRefusal': refusal,
        'admissionRequested': False,
        'pixInsightStarted': False,
    }


if __name__ == '__main__':
    candidate, material_path = map(Path, sys.argv[1:])
    print(json.dumps(main(candidate, material_path), ensure_ascii=True, indent=2, sort_keys=True))
