"""Local PDF/UA-1 profile experiment exclusively for the synthetic tagged fixture."""
from pathlib import Path
import sys
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DecodedStreamObject

source, target = map(Path, sys.argv[1:])
reader = PdfReader(source)
title = 'Digital StarGate - Test sintetico PDF'
if reader.metadata.title != title or len(reader.pages) != 1 or '/StructTreeRoot' not in reader.root_object:
    raise ValueError('Expected tagged synthetic BKL-050 fixture')
writer = PdfWriter(clone_from=reader)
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
with target.open('xb') as stream:
    writer.write(stream)
assert PdfReader(target).pages[0].extract_text() == reader.pages[0].extract_text()
