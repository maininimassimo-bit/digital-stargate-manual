import catalog from "./faq.json" with { type: "json" };
import { weatherFaq } from "./weather-faq.mjs";

const byId = new Map(catalog.map(entry => [entry.id, entry]));
const clarify = "Non ho riconosciuto con certezza la domanda. Puoi ripeterla indicando lo strumento o l’argomento?";

export async function answerPortalQuestion(slot, sources) {
  const matches = new Set();
  for (const resolution of slot?.resolutions?.resolutionsPerAuthority ?? []) {
    if (resolution.status?.code !== "ER_SUCCESS_MATCH") continue;
    for (const entry of resolution.values ?? []) matches.add(entry.value?.id);
  }
  if (matches.size !== 1) return clarify;
  return answerCatalogEntry([...matches][0], sources);
}

export async function answerCatalogEntry(id, sources) {
  const record = byId.get(id);
  if (!record) return clarify;
  if (record.topic === "weather") {
    return weatherFaq(Number(record.id.slice("weather-".length)), sources);
  }
  return record.answer;
}
