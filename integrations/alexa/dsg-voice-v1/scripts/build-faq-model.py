"""Import the reviewed Italian FAQ Markdown and rebuild its ASK model entries."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "skill-package/interactionModels/custom/it-IT.json"
CATALOG = ROOT / "src/faq.json"
TOPICS = ("instruments", "sky", "weather", "sessions", "portal", "manual")
EXPECTED = dict(zip(TOPICS, (81, 25, 17, 92, 108, 109)))
SPOKEN = {
    "eagle3": "eagle tre", "c8": "c otto", "200p": "duecento p",
    "m27": "messier ventisette", "phd2": "p h d due", "m 42": "messier quarantadue",
    "m 13": "messier tredici", "ic 1805": "i c milleottocentocinque",
    "ngc 2392": "n g c duemilatrecentonovantadue", "m 51": "messier cinquantuno",
    "f3": "f tre",
}
INTENT = "AskPortalQuestion"
TYPE = "DSGPortalQuestion"
# These intents also serve the same catalog entry when Alexa matches a literal sample.
DIRECT_ENTRIES = {
    "LocateObservatory": "instruments-01", "ExplainPortalSearch": "portal-03",
    "ExplainObserving": "sessions-01", "GetWindForecast": "weather-05",
}


def model_phrase(question):
    text = question.casefold().replace("’", "'").replace(".", "")
    return " ".join(re.sub(r"[^\w\s']", " ", text).split())


def load_markdown(path):
    entries = []
    counts = Counter()
    topic = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        section = re.fullmatch(r'<a id="parte-([1-6])"></a>', line)
        if section:
            topic = TOPICS[int(section[1]) - 1]
        pair = re.fullmatch(r"\| ([^|]+?\?) \| (.+) \|", line) or re.fullmatch(
            r"- \*\*(.+?\?)\*\* (.+)", line
        )
        if pair:
            if topic is None:
                raise ValueError("Question outside a catalog topic")
            counts[topic] += 1
            entries.append(dict(id=f"{topic}-{counts[topic]:02d}", question=pair[1],
                                answer=pair[2], topic=topic))
    if counts != EXPECTED:
        raise ValueError(f"Unexpected FAQ counts: {counts}")
    return entries


def json_line(value):
    return json.dumps(value, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-markdown", type=Path)
    args = parser.parse_args()
    if args.import_markdown:
        entries = load_markdown(args.import_markdown)
    else:
        entries = json.loads(CATALOG.read_text(encoding="utf-8"))
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    language = model["interactionModel"]["languageModel"]
    intents = [intent for intent in language["intents"] if intent["name"] != INTENT]
    types = [slot for slot in language["types"] if slot["name"] != TYPE]
    reserved = {model_phrase(s): intent["name"] for intent in intents for s in intent["samples"] if "{" not in s}
    values = []
    seen = set()
    for entry in entries:
        phrase = model_phrase(entry["question"])
        spoken = phrase
        for written, pronunciation in SPOKEN.items():
            spoken = re.sub(r"\b" + re.escape(written) + r"\b", pronunciation, spoken)
        variants = [phrase] if phrase == spoken else [phrase, spoken]
        for value in variants:
            collision = value in reserved and DIRECT_ENTRIES.get(reserved[value]) != entry["id"]
            if len(value) > 140 or collision or value in seen:
                raise ValueError(f"Duplicate, reserved or overlength slot value: {value}")
            seen.add(value)
        name = {"value": phrase}
        if spoken != phrase:
            name["synonyms"] = [spoken]
        values.append({"id": entry["id"], "name": name})
    intents.append({"name": INTENT, "slots": [{"name": "Question", "type": TYPE}],
                    "samples": ["{Question}", "dal manuale {Question}", "dal portale {Question}"]})
    # One line per utterance value keeps diffs readable and the model easy to import.
    intent_lines = ",\n".join("        " + json_line(row) for row in intents)
    type_lines = ",\n".join("        " + json_line(row) for row in types)
    value_lines = ",\n".join("          " + json_line(row) for row in values)
    output = (
        '{\n  "interactionModel": {\n    "languageModel": {\n'
        f'      "invocationName": {json_line(language["invocationName"])},\n'
        f'      "intents": [\n{intent_lines}\n      ],\n'
        f'      "types": [\n{type_lines},\n        {{"name": "{TYPE}", "values": [\n'
        f'{value_lines}\n        ]}}\n      ]\n    }}\n  }}\n}}\n'
    )
    if language.keys() != {"invocationName", "types", "intents"} or model.keys() != {"interactionModel"} or model["interactionModel"].keys() != {"languageModel"}:
        raise ValueError("Unexpected model fields; preserve them before rebuilding the Italian model.")
    if not (len(intents) <= 250 and len(intents) + len(types) + 1 <= 350
            and len(output.encode("utf-8")) < 1_500_000):
        raise ValueError("Model exceeds ASK limits")
    json.loads(output)
    if args.import_markdown:
        CATALOG.write_bytes(("[\n" + ",\n".join("  " + json_line(e) for e in entries) + "\n]\n").encode("utf-8"))
    MODEL.write_bytes(output.encode("utf-8"))


if __name__ == "__main__":
    main()
