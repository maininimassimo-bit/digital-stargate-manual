# Cigno | Confronto PSF sulle quattro visite originali

Il FITS centrale del 15 luglio 2018 è stato recuperato all'URL IRSA del prodotto con `gzip=false` e richiesta di rivalidazione della cache. L'impronta SHA‑256 è fissata nel protocollo. Il file contiene 23 × 23 pixel finiti con somma unitaria e FWHM di 1,3935 pixel, uguale al log di elaborazione della stessa esposizione. Le quattro visite originali hanno ora tutte la PSF centrale d'archivio. [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

Il confronto conserva le 21 coppie congelate, le immagini e le maschere originali e i fattori di larghezza 0,90, 1,00 e 1,10. Sono riusciti tutti i 252 fit. Il campione comune contiene 59 stelle isolate. Per ogni visita si stima lo zero nominale localmente e si ricava la correzione differenziale dalle altre tre visite, usando le stelle di stima della stessa divisione spaziale. I bersagli e le stelle di verifica sono esclusi dalla stima in ciascuna divisione.

| Visita | Larghezza 0,90, zero comune | Larghezza 0,90, correzione trasferita | Larghezza 1,10, zero comune | Larghezza 1,10, correzione trasferita |
| --- | ---: | ---: | ---: | ---: |
| 1 luglio | 0,1104 | 0,0524 | 0,0815 | 0,0712 |
| 15 luglio | 0,1214 | 0,0577 | 0,0693 | 0,0902 |
| 30 luglio | 0,1415 | 0,0721 | 0,0584 | 0,1002 |
| 14 agosto | 0,1147 | 0,0541 | 0,0855 | 0,0637 |

I valori sono mediane, in magnitudini, delle mediane degli scarti assoluti delle coppie nelle quattro divisioni. A larghezza 0,90, 20 coppie su 21 migliorano in tutte le visite rispetto allo zero comune della stessa larghezza. Rispetto alla larghezza nominale 1,00, migliorano 16 coppie su 21 dopo aggregazione per coppia sulle quattro visite. Il vantaggio rispetto alla larghezza nominale è più stabile sotto 4,5 secondi d'arco. Nello strato più largo, il segno della mediana può cambiare escludendo una coppia. A larghezza 1,10 il 15 e il 30 luglio peggiorano rispetto allo zero comune.

Il risultato completa il confronto interno al campo del Cigno con il campione fissato. I risultati restano descrittivi perché gli stessi oggetti ricorrono nelle visite e nelle divisioni. La validazione su altri campi e quella del flusso assoluto restano aperte.

Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine Cigno-Coppie-PS1-PSF, Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, Orion-Poisson-GLS/fonti, il runtime scientifico NumPy/Astropy e un nuovo output. `strati.py` verifica il rapporto e ripete l'analisi di sensibilità, con un nuovo percorso di uscita come argomento.
