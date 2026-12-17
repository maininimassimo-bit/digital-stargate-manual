# BKL-046 | Qualifica del profilo empirico verde per il trasferimento a IC 1805

Il profilo radiale effettivo è stimato sui campioni verdi del campo M8–M20. La separazione è simultanea per stella e posa. I fit usano 27 stelle e sette pose, per 189 associazioni. La verifica usa altre 26 stelle e altre sette pose, per 182 associazioni. Il fondo planare è stimato nell'anello 9–12 pixel. L'ampiezza viene adattata nella regione interna a 4 pixel, mentre l'errore è misurato tra 4 e 8 pixel. I concorrenti gaussiani e Moffat usano lo stesso raggio a metà altezza stimato in addestramento. L'errore RMS nelle ali è espresso in percentuale del segnale medio nel nucleo.

| Profilo | Mediana dell'errore nelle ali | P90 |
| --- | ---: | ---: |
| Empirico | 35,48% | 280,17% |
| Gaussiano | 33,29% | 277,96% |
| Moffat | 32,93% | 275,57% |

Il candidato empirico ha un errore maggiore di entrambi i riferimenti. Una diagnosi successiva confronta i centroidi archiviati con centri ricalcolati usando soltanto il nucleo, sulla medesima selezione dei due bracci. La selezione conserva 93 associazioni di fit e 95 candidate alla verifica. Nella corona verde più interna il supporto passa da 14 a 18 campioni. Entrambi i conteggi sono sotto il minimo prefissato di 20, quindi il banco registra il rifiuto e nessuna nuova stima viene qualificata. Il campione di verifica è già stato osservato nel primo confronto. La diagnosi non costituisce una conferma cieca. Questo profilo empirico resta escluso dal trasferimento su IC 1805.

## Provenienza e correzione

Le intestazioni dei 15 FITS originali di M8–M20 riportano ZWO ASI2600MC Pro e RGGB. Il catalogo verificato dei CR2 di IC 1805 riporta Canon EOS 40D in tutti i 39 EXIF delle pose luminose. Il documento del precedente confronto M8–M20 attribuisce erroneamente quel campo a Canon. La correzione riguarda la provenienza e non cambia immagini, maschere, metodi o risultati pubblicati. [Riscontro precedente M8–M20](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/9308e5d8d101e1595fdc521f70d70fc0630e5ebc)

Due esecuzioni per ciascun confronto riproducono gli stessi byte. Per replicare, eseguire stima.py e poi diagnosi-centri.py con il driver M8–M20, lo ZIP dei mosaici calibrati e un nuovo output. provenienza.py rilegge l'archivio FITS originale di M8–M20 e il catalogo locale di IC 1805. Nessun avvio PixInsight o chiusura scientifica.
