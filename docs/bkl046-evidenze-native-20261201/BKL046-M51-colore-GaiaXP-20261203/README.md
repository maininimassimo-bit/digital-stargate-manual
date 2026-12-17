# BKL-046 · Colore strumentale diretto e bilineare di M51 rispetto a Gaia XP

Il confronto usa le 58 stelle comuni alle tre pose Canon EOS 6D. La ripartizione delle 29 stelle di stima e 29 di verifica dipende soltanto dall'hash dei loro identificativi Gaia. Per ogni metodo i coefficienti sono stimati sulla sola prima posa e poi applicati a tutte e tre. Il riferimento B−R integra il flusso fotonico Gaia XP in due finestre rettangolari, 440–490 e 610–690 nm, con due controlli che spostano entrambe le finestre di ±10 nm. Sono valutati uno zero mediano a pendenza fissa e un modello lineare con pendenza libera.

| Posa | P90 diretto / bilineare, solo zero (mag) | P90 diretto / bilineare, modello lineare (mag) |
| --- | ---: | ---: |
| 1 | 0,1543 / 0,1501 | 0,1077 / 0,0864 |
| 2 | 0,1621 / 0,1618 | 0,1046 / 0,0744 |
| 3 | 0,1941 / 0,1763 | 0,0977 / 0,1002 |

Con le finestre nominali e il modello lineare, nella posa 2 l'intervallo P05–P95 della differenza appaiata bilineare meno diretto è −0,0453 a −0,0059 mag. Per le pose 1 e 3 comprende zero. Il risultato della posa 2 conserva il segno con entrambi gli spostamenti di finestra. Per la sola correzione dello zero, tutti e tre gli intervalli nominali comprendono zero. Il rapporto conserva 4.096 ricampionamenti appaiati per stella in forma di statistiche. Le stelle e le pose sono le stesse nei confronti, quindi i risultati fra pose sono dipendenti.

Le finestre sono un riferimento sintetico. La risposta ottica effettiva non è stata misurata e la ripartizione per identificativo non garantisce indipendenza spaziale. Restano aperti la calibrazione assoluta, il controllo su acquisizioni indipendenti della stessa configurazione e il confronto da più pose su griglia comune. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages` e un nuovo `--output`. Verifica i due rapporti fotometrici e il VOTable Gaia XP mediante SHA-256 prima della stima.
