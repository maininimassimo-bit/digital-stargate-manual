import test from "node:test";
import assert from "node:assert/strict";
import model from "../skill-package/interactionModels/custom/it-IT.json" with { type: "json" };
import { handleIntent } from "../src/voice.mjs";

const cases = [
  ["dove si trova digital stargate", "LocateObservatory", /Manciano/],
  ["dal portale come cerco una parola in tutto il portale", "ExplainPortalSearch", /ricerca del portale/],
  ["dal manuale cosa significa observing nel manuale", "ExplainObserving", /sequenza osservativa in corso/],
  ["dal manuale a cosa serve la cupola", "VisitDome", /copertura mobile protegge/],
  ["dal manuale quanto vento è previsto", "GetWindForecast", /^Previsione verificata dal test$/],
];

for (const [phrase, intent, expected] of cases) {
  test(phrase, async () => {
    const matches = model.interactionModel.languageModel.intents.filter(entry => entry.samples.includes(phrase));
    assert.deepEqual(matches.map(entry => entry.name), [intent]);
    const calls = [];
    const result = await handleIntent(intent, {}, {
      async getForecast(request) {
        calls.push(request);
        return { speech: "Previsione verificata dal test" };
      }
    });
    assert.match(result.response.outputSpeech.text, expected);
    assert.equal(result.response.shouldEndSession, false);
    assert.deepEqual(calls, intent === "GetWindForecast" ? [{ period: "stanotte", hours: 3, question: 5 }] : []);
  });
}
