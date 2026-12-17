# BKL-046 — Sensibilità del raccordo saturo NGC288 al campo di allineamento

Il test mantiene la larghezza di raccordo a tre pixel e confronta griglie di traslazione ±1 e ±2 pixel, entrambe con passo 0,25 pixel. Per ogni combinazione si fissa lo stesso insieme di pixel delle ali per tutte le traslazioni dei due fotogrammi brevi. Il confronto fotometrico usa l’intersezione dei pixel validi di tutte le immagini allineate, con il requisito di copertura originale del 97%. Il flusso della posa lunga si misura sugli stessi pixel, mentre il riferimento breve allineato dipende dalla griglia.

Delle 64 coppie sorgente–posa originali, le 23 già escluse restano escluse. Le 41 restanti producono 164 combinazioni di guida e fondo. In 80 manca un supporto fisso sufficiente sulle ali e in 44 un supporto comune di apertura sufficiente. Le 40 misurabili sono dieci coppie sorgente–posa, relative a due sorgenti e sette pose lunghe, con le stesse due pose brevi.

| Griglia | Errore mediano assoluto somma diretta | Errore mediano assoluto raccordo | Entro 5% somma diretta | Entro 5% raccordo | RMS mediano residuo al bordo, raccordo |
| --- | ---: | ---: | ---: | ---: | ---: |
| ±1 px | 1,25% | 2,46% | 36/40 | 24/40 | 319,22 e⁻/s |
| ±2 px | 1,41% | 2,81% | 36/40 | 22/40 | 473,74 e⁻/s |

La griglia più ampia usa almeno uno spostamento nuovo in tutti i 40 confronti. In 24 almeno uno dei fit arriva al nuovo bordo. A parità di supporto, il raccordo con griglia più ampia aumenta l’errore assoluto in 36 confronti e il residuo al bordo in 40. Il fit sulle ali, da solo, non verifica l’accuratezza del nucleo ricomposto. Il test non sceglie una griglia operativa universale. Resta necessario un riferimento di allineamento indipendente per distinguere spostamento, differenze di profilo e ridistribuzione della carica.

Due esecuzioni hanno prodotto byte identici per il rapporto finale. Nessuna nuova osservazione indipendente, esecuzione PixInsight o chiusura scientifica.

- [Confronto di ricomposizione precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/5fd19dc37fcb06be1e02ff0c1546909e414d4b98/docs/project/bkl046-acs-ngc288-real-saturation-recomposition-20261207)
