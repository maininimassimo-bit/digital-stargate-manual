# BKL-046 — Calibrazione locale della varianza IGAPS

Il protocollo NOISE_FLUX/3 confronta il trasferimento tra campi con due adattamenti locali. Per ciascun riquadro di verifica usa 12 selezioni riproducibili, con 4, 8 e 12 riquadri di calibrazione. Esclude le fasce vicine del rivelatore e impone una distanza angolare di 0,06° dalla verifica. Le selezioni e i budget condividono in parte i riquadri. I risultati sono riportati per campo.

| Campo | Riquadri di verifica | Errore mediano a 7×7 con trasferimento | Riscalatura da 1×1 con 4 riquadri | Stima locale 7×7 con 4 riquadri |
|---|---:|---:|---:|---:|
| 0857 | 25 | 21,3% | 7,7% | 9,6% |
| 0872 | 30 | 78,6% | 16,6% | 15,3% |
| 0842 | 211 | 13,8% | 13,8% | 14,7% |

La riscalatura con quattro riquadri riduce il forte errore di trasferimento nei primi due campi. Nel terzo il trasferimento era già vicino alla stima locale. La prova è retrospettiva, usa campi già esaminati e mantiene la selezione comune senza maschera Gaia. La verifica prospettica richiede campi mai usati e una maschera riproducibile.

Il file di conoscenza v105 lega lo studio al rendiconto e alla candidata separata IGAPS v4. I risultati non comportano chiusure scientifiche. La ripetizione della misura ha riprodotto riepilogo e dettagli byte per byte.