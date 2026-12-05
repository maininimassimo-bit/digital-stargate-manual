# Verifica dei limiti e del supporto DeMCELS

Sono stati riprodotti tutti i 48 fit della griglia originale, compresi i rifiuti. La griglia estesa copre 0,19–3,01″ di FWHM differenziale e traslazioni fino a ±2,40″. Il raggio del nucleo è stato variato fra 1,20 e 1,55″. I valori riportati sotto usano il raggio originale di 1,40″.

| Oggetto | LMC_c32_T15 | LMC_c36_T05 |
|---|---:|---:|
| SMP18 | 1,47–1,51″ | 1,75–1,81″ |
| SMP19 | 1,55–1,57″ | 2,11–2,13″ |

Gli ottimi per questi quattro abbinamenti restano interni per tutte le varianti. La differenza fra oggetti cresce nella LMC_c36_T05. Le ali trattenute conservano un errore RMS relativo fino al 9,2%. Le larghezze riguardano il modello differenziale proiettato. Gli angoli STIS differiscono e il contributo di profilo intrinseco, residui di fondo o contaminazione di banda non è separato.

La tessera LMC_c38_T04 di SMP19 resta esclusa. Le due immagini N662 hanno 225 zeri su 225 nella finestra centrale 15 × 15. Il prodotto sottratto ha invece 225 valori identici pari a 66,92995 nei byte FITS. Anche l'immagine N662 da 30 s di SMP30 è zero sui 225 pixel centrali. Il suo prodotto sottratto e l'immagine da 800 s hanno valori finiti e non costanti. In totale 14 prodotti su 18 superano il controllo. L'intersezione WCS da sola non garantisce dati utili nel ritaglio. I quattro FITS esclusi dal controllo restano nel censimento come esiti negativi.

    python -B estendi-griglia.py DIRECTORY_CENSIMENTO nuovo-riscontro.json
    python -B verifica-supporto.py DIRECTORY_CENSIMENTO nuovo-supporto.json
