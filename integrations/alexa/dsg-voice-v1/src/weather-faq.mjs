const UNAVAILABLE = "La proiezione meteo non è disponibile.";

export async function weatherFaq(index, sources) {
  if (!Number.isInteger(index) || index < 1 || index > 17) return UNAVAILABLE;
  const period = index === 2 ? "prossime ore" : "stanotte";
  const result = await sources.getForecast?.({ period, hours: 3, question: index });
  return result?.speech ?? UNAVAILABLE;
}

const metrics = {
  3: ["precipitationMm", "precipitazioni", "millimetri"],
  4: ["precipitationMm", "precipitazioni", "millimetri"],
  5: ["windSpeedKmh", "vento", "chilometri orari"],
  6: ["windGustKmh", "raffiche", "chilometri orari"],
  7: ["windSpeedKmh", "vento", "chilometri orari"],
  8: ["cloudCoverPct", "nuvolosità", "per cento"],
  9: ["relativeHumidityPct", "umidità", "per cento"],
  10: ["dewPointC", "punto di rugiada", "gradi Celsius"],
  11: ["temperatureC", "temperatura", "gradi Celsius"],
  16: ["windGustKmh", "raffiche", "chilometri orari"]
};

// The caller supplies sorted rows that passed the shared F9 contract and coverage checks.
export function describeWeatherQuestion(index, rows, expectedCount, formatTime, formatNumber) {
  if (index === 12 || index === 13 || index === 14) return ""; // The envelope already supplies coverage and provenance.
  if (index === 15) return "Sono disponibili " + rows.length + " campioni orari su " + expectedCount + ".";
  if (index === 17) return "Questo run è aggiornato. Quando scade lo segnalo e non lo leggo come previsione corrente.";
  const metric = metrics[index];
  if (!metric) return null; // Use the normal multi-parameter forecast for questions 1 and 2.
  const [key, label, units] = metric;
  const usable = rows.filter(({ weather }) => Number.isFinite(weather[key]) &&
    !(key === "precipitationMm" && weather.precipitationUncertain === true));
  if (!usable.length) return "Nelle ore coperte il dato per " + label + " è assente o indeterminato.";
  const missing = rows.filter(row => !usable.includes(row));
  const times = selected => selected.map(row => formatTime(Date.parse(row.validAtUtc))).join(", ");
  const suffix = missing.length ? " Dato per " + label + " mancante o indeterminato alle " + times(missing) + "." : "";
  const values = usable.map(row => row.weather[key]);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const unitValue = n => formatNumber(n, key === "precipitationMm" ? 4 : 1) + " " + units;
  if (index === 3) {
    // Start a new total at every gap; never report a whole-night sum across missing samples.
    const groups = [];
    for (const row of usable) {
      const start = Date.parse(row.validAtUtc);
      const last = groups.at(-1);
      if (last && last.end === start) {
        last.end += 3_600_000;
        last.total += row.weather.precipitationMm;
      } else {
        groups.push({ start, end: start + 3_600_000, total: row.weather.precipitationMm });
      }
    }
    return groups.map(g => "Dalle " + formatTime(g.start) + " alle " + formatTime(g.end) +
      ", precipitazioni previste " + unitValue(g.total) + ".").join(" ") + suffix;
  }
  if (index === 4) {
    const rainy = usable.filter(row => row.weather[key] > 0);
    return (rainy.length ? "Precipitazioni previste nelle ore che iniziano alle " + times(rainy) + "." :
      "Zero millimetri previsti nelle ore con un valore disponibile.") + suffix;
  }
  if ([6, 7, 11, 16].includes(index)) {
    const extreme = index === 11 ? min : max;
    const when = times(usable.filter(row => row.weather[key] === extreme));
    const name = {6: "Raffica massima", 7: "Vento massimo", 11: "Temperatura minima", 16: "Raffica massima"}[index];
    return name + " nei campioni disponibili, " + unitValue(extreme) + ", alle " + when + "." + suffix;
  }
  const trend = index === 9 ? "Il primo valore disponibile è " + unitValue(values[0]) +
    " e l’ultimo è " + unitValue(values.at(-1)) + ". " : "";
  return trend + "Per " + label + ", minimo " + unitValue(min) + " e massimo " + unitValue(max) + "." + suffix;
}
