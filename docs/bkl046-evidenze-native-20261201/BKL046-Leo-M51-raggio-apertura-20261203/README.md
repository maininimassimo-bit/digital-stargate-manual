# BKL-046 · Sensibilità al raggio nell'applicare al Tripletto la calibrazione M51

Si ricalcola il colore bilineare con raggi 4, 6 e 8 pixel nativi, preservando centroidi e anello 9–13 pixel. I rapporti a raggio 6 dei due campi sono riprodotti byte per byte. Tutti i raggi conservano la stessa coorte. Per ogni raggio, il modello lineare BP−RP usa 29 stelle della prima posa M51 e si verifica su 29 stelle M51 escluse dalla stima e 50 stelle del Tripletto.

| Raggio | P90 M51, pose 1 / 2 / 3 (mag) | P90 Tripletto, pose 1 / 2 / 3 (mag) | Scarto mediano Tripletto (mag) |
| --- | ---: | ---: | ---: |
| 4 pixel | 0,068 / 0,061 / 0,105 | 0,129 / 0,104 / 0,111 | +0,042 / +0,027 / +0,034 |
| 6 pixel | 0,087 / 0,080 / 0,106 | 0,101 / 0,133 / 0,105 | +0,034 / +0,024 / +0,029 |
| 8 pixel | 0,117 / 0,106 / 0,110 | 0,121 / 0,142 / 0,144 | +0,035 / +0,025 / +0,031 |

Lo scarto mediano resta positivo a tutti i raggi. Il P90 cambia in modo diverso secondo posa e campo. Il controllo esclude soltanto che il cambio di raggio, nell'intervallo provato e con questo anello, elimini sistematicamente lo scarto osservato. Rimangono da verificare la risposta ottica del sistema, la dipendenza dalla notte e i prodotti nativi. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica il codice e i rapporti precedenti con SHA-256 prima di rileggere i RAW.
