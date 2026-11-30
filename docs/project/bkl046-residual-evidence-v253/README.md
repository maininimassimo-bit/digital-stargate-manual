# BKL-046 — Dipendenza dalla finestra di velocità WHAM

Il ricalcolo usa la tabella cinematica WHAM DR1 del 12 settembre 2017. I 29 spettri sono associati per blocco e puntamento ai confronti MDW già congelati. Il controllo verifica INTEN e ERROR contro la tabella integrata, esclude il riempimento della struttura FITS e integra i canali con una regola lineare agli estremi effettivamente coperti. La varianza diagonale riportata omette la covarianza e i sistematici.

Su IC 1396 tutti i 13 spettri coprono ±80 km/s. L'integrazione indipendente differisce dal rilascio di al massimo 0,079 R. Su IC 1805 nessuno dei 16 copre interamente ±80 km/s. La finestra ±95 km/s è incompleta per tutti i 29 spettri. La finestra ±60 km/s è coperta da tutti.

Con ±60 km/s, le intensità mediane scendono di 1,77 R su IC 1805 e di 0,53 R su IC 1396 rispetto alla tabella integrata. Il rango con MDW vale 0,974 e 0,978, rispetto a 0,976 e 0,978 con le intensità pubblicate. Lo stesso rango si conserva nei due sottoinsiemi nominalmente disgiunti già fissati. La dipendenza dalla finestra è misurabile sul flusso. Il confronto resta privo di una calibrazione del continuo o del passabanda MDW, per il quale il rilascio riporta una banda nominale di 3 nm centrata a 656,3 nm. Zero chiusure scientifiche. [Dati WHAM](https://www.astro.wisc.edu/research/research-areas/galactic-astronomy/wham/wham-sky-survey/wham-ss-data-release/) · [MDW DR1](https://arxiv.org/html/2510.22900v1)

Il progetto WHAM e il suo rilevamento H-alfa sono stati sostenuti principalmente dalla National Science Foundation.
