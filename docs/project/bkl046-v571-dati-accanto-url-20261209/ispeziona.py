"""Identify catalog values adjacent to external links in the v1.146 archive."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-v571-Citazioni-Incorporate-20261209/verifica.py"
PRIOR_SHA = "5d29462adddbb4dd1b03911e428d487474e3ad5bb092d1ef89b30cde2d34b8f8"


def objects(value):
    if isinstance(value, dict):
        yield value
        value = value.values()
    elif not isinstance(value, list):
        return
    for child in value:
        yield from objects(child)


def classification(domain, key, record):
    if domain == "api.github.com" and key == "url" and "sha" in record:
        return "repositoryTreeMetadata"
    if domain == "gitlab.com" and key == "url" and "commit" in record:
        return "repositoryTreeMetadata"
    if domain == "classic.sdss.org" and key == "url" and isinstance(record.get("sourceRows"), list):
        return "sdssValues"
    if domain == "gea.esac.esa.int" and key in ("url", "finalUrl") and isinstance(record.get("rows"), list):
        return "gaiaValues"
    if domain == "www.cosmos.esa.int" and key == "value" and {"datatype", "ucd", "name"} <= record.keys():
        return "votableParameter"
    if domain == "arxiv.org" and key == "link" and "content-type" in record:
        return "httpLinkHeader"
    if domain == "arxiv.org" and key in ("url", "retrievalUrl") and "paperVersion" in record:
        return "reportedScientificQuantities"
    if key == "endpoint" and domain == "gea.esac.esa.int" and "plannedRequests" in record:
        return "queryEndpoint"
    if key in ("url", "finalUrl") and ("sha256" in record or "headers" in record):
        return "retrievalMetadata"
    if key in ("url", "sourceUrl") and ("scope" in record or "schema" in record):
        return "documentationReference"
    raise ValueError(f"Unclassified external context for {domain}")


def inspect(archive_path, source, index, tools):
    tools["exact"](archive_path, tools["CAPSULE_SHA"])
    hosts = set(source["reportsPerHost"]) - {"pixinsight.com"}
    expected = {row["id"]: row["sha256"] for row in source["reports"]
                if hosts.intersection(row["urlHostMatches"])}
    matched = [row for row in index["embeddedReports"] if row["id"] in expected]
    if len(matched) != len(expected):
        raise ValueError("Selected report coverage differs")
    by_host, material = {}, {}
    with tools["ZipFile"](archive_path) as zipped, zipped.open("objects/Conoscenza-PixInsight-v1.146.json") as stream:
        for item in sorted(matched, key=lambda row: row["start"]):
            stream.seek(item["start"])
            raw = stream.read(item["endExclusive"]-item["start"])
            if sha256(raw).hexdigest() != expected[item["id"]]:
                raise ValueError("Report digest differs")
            for record in objects(json.loads(raw)):
                data_objects = set()
                for key, value in record.items():
                    if not isinstance(value, str):
                        continue
                    for match in tools["PATTERN"].finditer(value):
                        domain = urlsplit(match.group()).hostname
                        if domain not in hosts:
                            continue
                        kind = classification(domain, key, record)
                        by_host.setdefault(domain, Counter())[kind] += 1
                        if kind in ("gaiaValues", "sdssValues"):
                            data_objects.add(kind)
                for kind in data_objects:
                    data = record["rows" if kind == "gaiaValues" else "sourceRows"]
                    member = material.setdefault(item["id"], {"sha256": item["sha256"], "lists": []})
                    member["lists"].append({"category": kind, "rowCount": len(data)})
    if set(by_host) != hosts or not material:
        raise ValueError("Catalog or host evidence missing")
    return {"reportsVerified": len(expected), "linkContexts": by_host, "catalogFields": material}


def main(output):
    if sha256(PRIOR.read_bytes()).hexdigest() != PRIOR_SHA:
        raise ValueError("URL verifier differs")
    tools = runpy.run_path(str(PRIOR))
    origin = tools["DISK"] / "BKL046-v571-fonti-incorporate-v1/riscontro.json"
    coverage = tools["DISK"] / "BKL046-v571-perimetro-consegna-v1/perimetro-locale.json"
    source = json.loads(tools["exact"](origin, "e939a73e25bafeba1fc63853ba7f56f69af9213c3b9ab0c41aa4a10398712037"))
    index = json.loads(tools["exact"](coverage, "a1b04118f9469deb6ed07f97398da1757de3df246f98aa2e8b600ae5601015fe"))
    left, right = (inspect(path, source, index, tools) for path in tools["CAPSULES"])
    if left != right:
        raise ValueError("Findings differ across physical copies")
    result = {"schema": "BKL046_V571_CATALOG_CONTEXT_V1", "capsuleSha256": tools["CAPSULE_SHA"],
              "findings": left, "archiveCopiesVerified": 2, "completeDistributionCleared": False,
              "publisherInvoked": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
