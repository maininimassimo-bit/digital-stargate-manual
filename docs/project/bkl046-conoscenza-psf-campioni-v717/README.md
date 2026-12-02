# BKL-046 · Originali su PSF e campioni astrometrici v717

Il lotto ripristina i byte di 25 rapporti della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono stati esaminati gli esiti e i limiti, compresi casi di mancata rilevazione e verifiche su campioni separati. I rapporti 184 e 189 restano in revisione dopo il controllo conservativo dei contenuti. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 126–135 | Misura PSF, fondo, orientamento, saturazione ideale e separazione di sorgenti sovrapposte | Gli esiti dipendono da profili, impostazioni e campi sintetici fissati. La replica con nuovi semi riguarda il medesimo disegno. |
| 136–139 | Varianza su singoli frame, verifica con campioni di rumore indipendenti, riconciliazione FFTRegistration e ricampionamento a geometria nota | Restano distinte la conservazione del flusso, la stima della registrazione e la verifica su morfologie astronomiche riservate. |
| 176, 177, 180, 181, 183 | Protocolli e pilota astrometrico con geometria ideale e inizializzazione nota, rilettura e riproduzione | La stima di raffinamento con inizializzazione nota lascia aperta la robustezza di una soluzione cieca. |
| 186–188, 191–193 | Ricevute di ricostruzione delle geometrie, conteggi dei rigetti e confronto statistico | Le ricevute non equivalgono a nuove esecuzioni native e mantengono i rigetti del protocollo. |

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v716](../bkl046-conoscenza-astrometria-v716/README.md)