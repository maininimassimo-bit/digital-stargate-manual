"""Summarise trusted local veraPDF XML, omitting host paths and text content."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

site, report, controls, experiment, output = map(Path, sys.argv[1:])
site = site.resolve()
rows = {}
versions = set()
for xml in (report, controls, experiment):
    root = ET.parse(xml)
    versions.add(root.find('./buildInformation/releaseDetails').get('version'))
    for job in root.findall('./jobs/job'):
        source = Path(job.findtext('item/name')).resolve()
        name = source.relative_to(site).as_posix() if xml == report else 'synthetic/' + source.name
        validation = job.find('validationReport')
        if (validation is None or validation.get('jobEndStatus') != 'normal'
                or validation.get('profileName') != 'PDF/UA-1 validation profile'
                or name in rows or job.find('item').get('size') != str(source.stat().st_size)):
            raise ValueError(name)
        details = validation.find('details')
        rows[name] = dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                          compliant=validation.get('isCompliant') == 'true',
                          passedChecks=int(details.get('passedChecks')),
                          failedChecks=int(details.get('failedChecks')),
                          failedRules=sorted(r.get('clause') + '#' + r.get('testNumber')
                                       for r in details.findall('rule') if r.get('status') == 'failed'))
    if xml == report and set(rows) != {p.relative_to(site).as_posix() for p in site.rglob('*.pdf')}:
        raise ValueError('Inventory mismatch')
if len(versions) != 1 or len([n for n in rows if n.startswith('synthetic/')]) != 3:
    raise ValueError('Expected one validator version and three synthetic controls')
output.write_text(json.dumps(dict(veraPDF=versions.pop(),profile='ua1',rows=rows),indent=2)+'\n',encoding='utf-8')
