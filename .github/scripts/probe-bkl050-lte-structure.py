"""Only process local Chrome LTE or UPS fixtures. Original PDFs are never input or output."""
from pathlib import Path
import json
import sys
from pypdf.generic import TextStringObject
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, ArrayObject, NameObject as N, DecodedStreamObject

source, target = (Path(arg).resolve() for arg in sys.argv[1:])
repo = Path(__file__).resolve().parents[2]
names = {'audit-v11', 'relazione-v10', 'riepilogo-v10', 'profili'}
if not __debug__ or target.is_relative_to(repo) or source.is_relative_to(repo):
    raise ValueError('Use isolated paths outside repository with assertions enabled')
ups = {f.stem for f in source.glob('*.pdf')} == {'collaudo-powerwalker-vevor', 'continuita-ups-avvisi-sms'}
if ups:
    names = {'collaudo-powerwalker-vevor', 'continuita-ups-avvisi-sms'}
assert {f.stem for f in source.glob('*.pdf')} == names
target.mkdir()


def fix_lists(node, writer):
    if isinstance(node, int):
        return
    obj = node.get_object()
    if isinstance(obj, list):
        for item in obj:
            fix_lists(item, writer)
    elif obj.get('/S') == '/LI':
        kids = obj['/K']
        assert len(kids) > 1 and kids[0].get_object()['/S'] == '/Lbl'
        assert all(item.get_object()['/S'] in ('/NonStruct', '/Link') for item in kids[1:])
        body = DictionaryObject({N('/Type'): N('/StructElem'), N('/S'): N('/LBody'),
                                 N('/P'): obj.indirect_reference, N('/K'): ArrayObject(kids[1:])})
        ref = writer._add_object(body)
        for child in kids[1:]:
            child.get_object()[N('/P')] = ref
        obj[N('/K')] = ArrayObject([kids[0], ref])
    elif '/K' in obj:
        fix_lists(obj['/K'], writer)


for slug in sorted(names):
    f = source / (slug + '.pdf')
    reader = PdfReader(f)
    title = ('Prova locale UPS - ' if ups else 'Prova locale LTE - ') + slug
    assert reader.metadata.title == title and reader.root_object['/Lang'] == 'it-IT'
    writer = PdfWriter(clone_from=reader)
    root = writer.root_object
    assert '/Metadata' not in root
    if ups:
        assert '/RoleMap' not in root['/StructTreeRoot']
        root['/StructTreeRoot'][N('/RoleMap')] = DictionaryObject({N('/Strong'): N('/Span')})
    fix_lists(root['/StructTreeRoot'], writer)
    links = json.loads(f.with_suffix('.json').read_text(encoding='utf-8'))
    annotations = [a.get_object() for p in writer.pages for a in p.get('/Annots', [])]
    assert len(links) == len(annotations)
    for (url, label), annotation in zip(links, annotations):
        assert label and annotation['/Subtype'] == '/Link'
        assert annotation['/A']['/URI'] == url and '/Contents' not in annotation
        annotation[N('/Contents')] = TextStringObject(label)
    meta = DecodedStreamObject()
    meta[N('/Type')] = N('/Metadata')
    meta[N('/Subtype')] = N('/XML')
    meta.set_data(f"""<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:pdfuaid="http://www.aiim.org/pdfua/ns/id/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<pdfuaid:part>1</pdfuaid:part>
<dc:title><rdf:Alt><rdf:li xml:lang="x-default">{title}</rdf:li></rdf:Alt></dc:title>
</rdf:Description></rdf:RDF></x:xmpmeta>""".encode())
    root[N('/Metadata')] = writer._add_object(meta)
    writer.create_viewer_preferences()
    writer.viewer_preferences.display_doctitle = True
    with (target / f.name).open('xb') as stream:
        writer.write(stream)
