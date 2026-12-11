"""Prepare and verify an exact M20 console extract for independent diagnostic review."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re

from diagnostica import SignedDiagnostic,need,review_statement

HERE=Path(__file__).parent
COVERAGE=HERE/"copertura.json"
COVERAGE_SHA="5a61ceb673b143bbf01eaaf36d06a2a4732df656962621ccadbc7d3ce4043a6c"
MODULE=Path("C:/Program Files/PixInsight/bin/MultiscaleProcessing-pxm.dll")

PREFIX=rb"[ \t]*(?:(?:\[\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?Z?\]|"
PREFIX+=rb"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?Z?)[ \t]+)?"
TAGS=rb"(?:<(?:end|cbr|raw|/raw|update|br)>)*"
SEARCH=re.compile(PREFIX+TAGS+rb"\* Searching for MARS reference data:"+TAGS+rb"[ \t]*")
MISSING=re.compile(PREFIX+TAGS+rb"(?:\*{1,3}[ \t]+)?(?:Error:[ \t]+)?"
                   rb"(No reference data found for filter 'R'\.?)"+TAGS+rb"[ \t]*")
CONFLICT=re.compile(rb"cover only|gradient model is extrapolated|reference mosaic|MARS search result|"
                    rb"Correcting gradient|Unable to read|No MARS database files|specified MARS database file does not exist|"
                    rb"Not an XMARS|corrupted XMARS|invalid astrometric solution|"
                    rb"Coordinate transformation error|reference frame ignored",re.I)


def matching_excerpt(console):
    need(type(console) is bytes and 0<len(console)<=1024**2,"M20_NATIVE_CONSOLE_BOUNDS")
    console.decode("utf-8","strict")
    if CONFLICT.search(console) or b"\0" in console:
        return None
    start=[]
    results=[]
    offset=0
    for raw in console.splitlines(keepends=True):
        line=raw.rstrip(b"\r\n")
        if SEARCH.fullmatch(line):
            start.append(offset)
        match=MISSING.fullmatch(line)
        if match:
            first,last=match.span(1)
            results.append((offset+first,last-first))
        offset+=len(raw)
    if len(start)!=1 or len(results)!=1 or start[0]>=results[0][0]:
        return None
    at,length=results[0]
    excerpt=console[at:at+length]
    return dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=sha256(console).hexdigest(),
                excerptSha256=sha256(excerpt).hexdigest(),offset=at,length=length)


def geometry(expected):
    raw=COVERAGE.read_bytes()
    need(sha256(raw).hexdigest()==COVERAGE_SHA,"M20_NATIVE_GEOMETRY_PIN")
    report=json.loads(raw)
    m20=report["fields"]["M20"]
    need(expected["atlasSha256"]==report["atlasSha256"] and expected["inputSha256"]==m20["inputSha256"] and
        expected["channel"]==report["searchFilter"]=="R" and
        m20["disjointFromDeclaredCircleCount"]==report["groupCounts"]["R"] and
        m20["lowerSeparationFromAllCirclesDeg"]>0,"M20_NATIVE_GEOMETRY_SCOPE")
    with MODULE.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==report["moduleSha256"],"M20_NATIVE_MODULE_PIN")
    return dict(geometryEvidenceSha256=COVERAGE_SHA,inputSha256=expected["inputSha256"],
                moduleSha256=report["moduleSha256"])


class TrustedConsoleReview:
    """The reviewer service signs the review body after independently inspecting the same capture."""
    def __init__(self, *, request_review, descriptor_sha256, signed_binding_sha256, verifier_settings, read_live):
        self._request=request_review
        self._descriptor=descriptor_sha256
        self._binding=signed_binding_sha256
        self._verifier_settings=dict(verifier_settings)
        self._read_live=read_live
        self._prepared=False
        self._result=None

    def review_console(self,expected,window,console):
        need(not self._prepared and self._read_live(expected,window) is True,"M20_NATIVE_REVIEW_ORDER")
        self._prepared=True
        review=matching_excerpt(console)
        if review is None:
            return None
        material=geometry(expected)
        body,excerpt=review_statement(expected,window,review,console,descriptor_sha256=self._descriptor,
            signed_binding_sha256=self._binding)
        need(self._read_live(expected,window) is True,"M20_NATIVE_REVIEW_AUTHORITY")
        packet=self._request({**body,**material},excerpt)
        if packet is None:
            return None
        signed=SignedDiagnostic(**self._verifier_settings,envelope=packet,console=console,
            descriptor_sha256=self._descriptor,signed_binding_sha256=self._binding,
            read_live=self._read_live,evidence=material)
        need(signed(expected,window,review,excerpt) is True,"M20_NATIVE_REVIEW_SIGNATURE")
        self._result=(dict(expected),dict(window),dict(review),excerpt,signed)
        return review

    def verify_diagnostic(self,expected,window,review,excerpt):
        if self._result is None or self._result[:4]!=(expected,window,review,excerpt):
            return False
        return self._result[4](expected,window,review,excerpt)
