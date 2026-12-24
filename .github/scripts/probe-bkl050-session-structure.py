"""Isolated test copies only. Never publish or replace original reports."""
from pathlib import Path
from pypdf.generic import TextStringObject
from pypdf import PdfReader,PdfWriter
from pypdf.generic import DictionaryObject,ArrayObject,NameObject as N,IndirectObject,DecodedStreamObject
import re
out=Path('session-ua-lab')
out.mkdir()
def fix(x):
 if isinstance(x,int):return
 o=x.get_object()
 if isinstance(o,list):
  for i in o:fix(i)
 elif isinstance(o,dict):
  if o.get('/S')=='/LI':
   k=o['/K']
   assert all(isinstance(i,IndirectObject) for i in k)
   assert k[0].get_object()['/S']=='/Lbl' and len(k)>1
   assert all(i.get_object()['/S'] in ('/Code','/NonStruct') for i in k[1:])
   body=DictionaryObject({N('/Type'):N('/StructElem'),N('/S'):N('/LBody'),N('/P'):o.indirect_reference,N('/K'):ArrayObject(k[1:])})
   ref=writer._add_object(body)
   for child in k[1:]:child.get_object()[N('/P')]=ref
   o[N('/K')]=ArrayObject([k[0],ref])
  elif '/K' in o:fix(o['/K'])
sources = sorted(Path("session-ua-local").glob("*.pdf"))
if len(sources) != 27 or not __debug__:
 raise ValueError("Expected 27 fixture PDFs and assertions enabled")
for source in sources:
 reader=PdfReader(source)
 title=reader.metadata.title
 assert re.fullmatch(r'Prova locale - \d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d',title)
 assert title.endswith(source.stem)
 writer=PdfWriter(clone_from=reader)
 root=writer.root_object['/StructTreeRoot']
 assert '/RoleMap' not in root and '/Metadata' not in writer.root_object
 root[N('/RoleMap')]=DictionaryObject({N('/Strong'):N('/Span')})
 fix(root)
 flagged=source.stem in ('2026-07-14_2026-07-15','2026-07-15_2026-07-16','2026-07-16_2026-07-17')
 annotations=[a.get_object() for page in writer.pages for a in page.get('/Annots', [])]
 assert len(annotations)==int(flagged)
 if flagged:
  link=annotations[0]
  assert link['/Subtype']=='/Link' and '/Contents' not in link
  assert link['/A']['/URI']=='https://maininimassimo-bit.github.io/digital-stargate-manual/project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/#q3-raw-01-sessioni-di-luglio'
  link[N('/Contents')]=TextStringObject('Consulta la verifica dei file RAW')
 NameObject=N
 metadata = DecodedStreamObject()
 metadata[NameObject('/Type')] = NameObject('/Metadata')
 metadata[NameObject('/Subtype')] = NameObject('/XML')
 metadata.set_data(f"""<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
 <rdf:Description rdf:about="" xmlns:pdfuaid="http://www.aiim.org/pdfua/ns/id/" xmlns:dc="http://purl.org/dc/elements/1.1/">
 <pdfuaid:part>1</pdfuaid:part>
 <dc:title><rdf:Alt><rdf:li xml:lang="x-default">{title}</rdf:li></rdf:Alt></dc:title>
 </rdf:Description></rdf:RDF></x:xmpmeta>""".encode())
 writer.root_object[NameObject('/Metadata')] = writer._add_object(metadata)
 writer.create_viewer_preferences()
 writer.viewer_preferences.display_doctitle = True
 with (out/source.name).open("xb") as stream:writer.write(stream)
 check=PdfReader(out/source.name)
 assert len(reader.pages)==len(check.pages)
 for a,b in zip(reader.pages,check.pages):
  assert a.get_contents().get_data()==b.get_contents().get_data()
  assert a.mediabox==b.mediabox and a.cropbox==b.cropbox
  assert a.extract_text()==b.extract_text()
 def normalized(text):
  return re.sub(r'\s|[•\u200b]','',text)
 assert normalized(''.join(page.extract_text() for page in check.pages))==normalized(source.with_suffix('.txt').read_text(encoding='utf8'))
print("PASS: 27 local report copies, text and page content streams preserved")
