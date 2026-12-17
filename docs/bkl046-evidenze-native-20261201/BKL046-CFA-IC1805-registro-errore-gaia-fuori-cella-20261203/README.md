# BKL-046 · IC 1805, residui Gaia rispetto al dominio del test Square

Sono stati riletti 1.123 vettori Gaia su 38 pose e confrontate le quattro norme con il rapporto congelato. In 902 associazioni su 1.123 entrambe le componenti del residuo Gaia differenziale rientrano in ±0,25 pixel. Il criterio corrisponde al limite per componente del controllo sintetico. La sola appartenenza a quell’intervallo non dimostra che la geometria o l’errore di flusso siano quelli del test Square.

Il confronto diagnostico successivo riproduce il precedente risultato selezionato e confronta tre correzioni sullo stesso insieme di associazioni. La mediana per stella usa esclusivamente pose precedenti. Le correzioni della posa corrente usano solo stelle di altre celle che dispongono a loro volta di almeno otto osservazioni precedenti.

| Insieme | Associazioni | P90 iniziale | Mediana storica della stella | Aggiunta della traslazione fuori cella | Aggiunta dell’affinità fuori cella |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tutte le associazioni con supporto comune | 792 | 0,381 | 0,310 | 0,307 | 0,315 |
| Selezione per accordo G1/G2 con supporto comune | 135 | 0,271 | 0,241 | 0,247 | 0,257 |

I valori sono in pixel nativi. Sul gruppo più ampio la correzione combinata migliore resta sopra il P90 di 0,30 pixel. Sul gruppo selezionato la mediana storica migliora più delle varianti combinate. La correzione affine non è qualificata per la produzione. L’analisi usa le pose archiviate, con dipendenze condivise tra associazioni. Non applica correzioni alle immagini né misura un effetto fotometrico reale.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti e la directory dei pacchetti Python.
