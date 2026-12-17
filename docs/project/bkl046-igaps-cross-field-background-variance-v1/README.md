# BKL-046 · Trasferimento della varianza IGAPS tra campi

Il controllo NOISE_FLUX/3 apprende sul campo 0834 e valuta tre coppie di pose r su campi diversi. Le coppie sono abbinate per anno di rilevazione; 0857 e 0872 furono osservati in notti diverse da 0834. Restano 266 riquadri dopo l'esclusione delle aree comprese nei rettangoli dei CCD di addestramento, ampliati di 0,05° su entrambi gli assi. I tre campi sono analizzati separatamente e possono avere aree sovrapposte tra loro.

La selezione comune usa qualità di rivelatore, rimozione del piano e soglia fissa sui residui. In questo confronto la maschera Gaia è disattivata per tutti i campi, perché il catalogo locale riguarda 0834. Possono restare sorgenti nei residui. La stima locale esclude la fascia del riquadro di verifica e le due fasce vicine. Le stime trasferite e locali sono misurate sulle stesse regioni di verifica.

| Campo | Riquadri | Errore mediano 7×7 trasferito senza covarianza / con covarianza | Errore locale con covarianza |
| --- | ---: | --- | ---: |
| 0857, 2003 | 25 | 12% / 21% | 8% |
| 0872, 2003 | 30 | 150% / 79% | 15% |
| 0842, 2013 | 211 | 62% / 14% | 14% |

Ogni previsione deriva solo dalle regioni di addestramento. Il rapporto dettagliato conserva i riquadri, le selezioni e le stime a 1×1, 3×3 e 7×7. Il confronto mostra che l'aggiunta della covarianza può migliorare o peggiorare il trasferimento. La calibrazione locale è più precisa o comparabile a 7×7 sui campi osservati. Restano da qualificare il protocollo su immagini di applicazione e l'operatore PixInsight nativo. Il criterio resta aperto.
