# BKL-046 · Risposta di laboratorio della Canon EOS 6D applicata a M51

La fonte pubblica contiene una misura monocromatica di una Canon EOS 6D con un obiettivo di laboratorio. Il replay ricostruisce tutte le 171 righe RGB pubblicate a partire dai segnali camera, dal fotodiodo e dalla sua curva di risposta. Lo scarto massimo è inferiore a 0,0000005 nelle unità del file, pari alla tolleranza di arrotondamento a sei decimali. Il modello principale integra direttamente la risposta relativa per irradianza con il flusso energetico Gaia XP fra 400 e 720 nm. Il rapporto include un controllo di troncamento e uno di sensibilità con un peso λ aggiuntivo. [Misura e codice di acquisizione fissati alla revisione](https://github.com/ilia3101/SpectralMeasurements/tree/b61a2870588244c4a99bb0b74f392d1837d0adf5) · [Scheda del fotodiodo TSL235](https://ams-osram.com/products/photodetectors/photodiodes/ams-tsl235-light-to-frequency)

Le 29 stelle di stima, le 29 stelle di verifica e la prima posa usata per la calibrazione sono le stesse del confronto precedente. Con pendenza unitaria, l'unico parametro stimato è lo zero cromatico.

| Posa | P90 diretto / bilineare con finestre rettangolari (mag) | P90 diretto / bilineare con curva misurata (mag) |
| --- | ---: | ---: |
| 1 | 0,1543 / 0,1501 | 0,1141 / 0,0808 |
| 2 | 0,1621 / 0,1618 | 0,0975 / 0,0669 |
| 3 | 0,1941 / 0,1763 | 0,1044 / 0,1025 |

Con la curva misurata tutti gli intervalli appaiati P05–P95 fra i metodi comprendono zero, anche nel modello con pendenza libera. Il miglioramento rispetto alle finestre rettangolari riguarda il riferimento con pendenza unitaria. La curva appartiene a un altro esemplare e il banco usa un'ottica diversa dal telescopio M51. Rimangono aperte la risposta del sistema completo, la calibrazione assoluta e la verifica su acquisizioni indipendenti della stessa configurazione. Zero avvii di PixInsight e zero chiusure scientifiche.

Il pacchetto sugli storage di progetto conserva i file del laboratorio accanto al verificatore. Lo script usa `--sources`, `--packages` e un nuovo `--output` e controlla le impronte delle misure, del codice di riferimento ed evidenze Gaia XP precedenti.
