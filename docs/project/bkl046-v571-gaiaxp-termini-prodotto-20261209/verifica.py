"""Bind the two archived ESA products to product-specific documentation."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile


NAME = 'BKL046-v571-v1146-capsula-locale.zip'
CAPSULE_PIN = '16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd'
PATHS = (Path(r'U:\coordinatore-r4-bkl046')/NAME, Path(r'O:\BKL046-v571-local-capsule-v1')/NAME)
SOURCE = '4458990005388621952'
PARENT = 'objects/Prove-GaiaXPy-campionamento-reale-v3.zip'
ESA_DR3 = ('https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/'
           'sec_dm_spectroscopic_tables/ssec_dm_')
AIP_DR3 = 'https://gaia.aip.de/metadata/gaiadr3/'
LICENSE = 'https://creativecommons.org/licenses/by-nc/3.0/igo/'
SPECS = {'CONTINUOUS': ('xp_continuous_mean_spectrum','53',
                        {'source_id','solution_id','bp_coefficients','rp_coefficients'}),
         'SAMPLED': ('xp_sampled_mean_spectrum','52',{'wavelength','flux','flux_error'})}


def archive_read(archive, member, limit):
    if archive.namelist().count(member) != 1 or not 0 < archive.getinfo(member).file_size <= limit:
        raise ValueError(f'Unexpected archived member: {member}')
    return archive.read(member)


def audit(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != CAPSULE_PIN:
        raise ValueError('Capsule SHA-256 differs')
    with ZipFile(BytesIO(raw)) as capsule:
        parent = archive_read(capsule, PARENT, 4_000_000)
    findings = []
    with ZipFile(BytesIO(parent)) as evidence:
        for kind,(table,doi_number,expected) in SPECS.items():
            member = f'real/Source-ESA-XP_{kind}-{SOURCE}-v1.zip'
            payload = archive_read(evidence,member,200_000)
            xml_name = f'XP_{kind}_Gaia_DR3_{SOURCE}.xml'
            with ZipFile(BytesIO(payload)) as source:
                if source.namelist() != [xml_name]:
                    raise ValueError('Different ESA DataLink archive')
                xml = archive_read(source,xml_name,800_000)
            fields = [node.get('name') for node in ET.fromstring(xml).iter()
                      if node.tag.rsplit('}',1)[-1] == 'FIELD']
            if not expected.issubset(fields):
                raise ValueError(f'Fields do not match {table}')
            findings.append({'datalinkProduct': f'XP_{kind}', 'dataRelease': 'Gaia DR3',
                'table': f'gaiadr3.{table}', 'containerMember': member, 'containerSha256': sha256(payload).hexdigest(),
                'xmlMember': xml_name, 'xmlSha256': sha256(xml).hexdigest(), 'fieldsVerified': sorted(expected),
                'esaTableDocumentation': ESA_DR3 + table + '.html',
                'aipProductLicenseMetadata': AIP_DR3 + table + '/',
                'aipTableDoi': f'https://doi.org/10.17876/gaia/dr.3/{doi_number}'})
    return findings


def main():
    first,second = map(audit,PATHS)
    if first != second:
        raise ValueError('Capsule copies disagree')
    print(json.dumps({'protocol':'BKL046_V571_GAIA_XP_PRODUCT_TERMS_BINDING_V1',
        'capsuleSha256':CAPSULE_PIN,'capsuleCopiesVerified':2,'products':first,
        'licensePublishedOnAipProductPages':LICENSE,
        'esaArchiveLicenseReference':'https://arxiv.org/html/2612.02808v1#S7.SS1',
        'releaseCreditInstructions':'https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/',
        'mixedCapsuleClearanceVerified':False,'destinationDecisionVerified':False,
        'uploadPerformed':False,'publisherInvoked':False},sort_keys=True,indent=2))


if __name__ == '__main__':
    main()
