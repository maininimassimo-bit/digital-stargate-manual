# BKL-046 · VPHAS+ Hα/r, pixel e mappe di confidenza

Per la coppia OmegaCAM NB_659/r selezionata sono stati riletti entrambi i FITS scientifici ESO e le mappe di confidenza associate da DataLink. La mappa ha la stessa estensione e le stesse dimensioni del CCD scientifico. Si usa il WCS scientifico per selezionare la posizione nativa e si legge la confidenza allo stesso indice di matrice. Otto CCD per filtro intersecano il campo. Nel confronto con i ritagli SODA concordano esattamente tutti i 34.068 campioni NB_659 e tutti i 34.072 campioni r confrontabili.

Delle 1.576 celle ZTF, la soglia minima di 90 in entrambe le immagini lascia 1.315 celle con almeno 20 campioni appaiati su 25. Restano 1.042 celle imponendo inoltre DQ zero e pixel finiti per tutte le quattro notti ZTF e la selezione PS1 r già verificata. In apertura centrale larga restano rispettivamente 554 e 471 celle, in apertura periferica larga 390 e 326. La soglia 100 riduce il supporto comune rispettivamente a 286 e 134 celle sul campo, quindi è mantenuta come sensibilità. La mappa di confidenza è usata come filtro di qualità e non come misura della varianza.

I valori dei pixel sono ancora in ADU. Questo controllo non qualifica una calibrazione diffusa o una sottrazione della riga. Restano da verificare la conversione relativa NB_659/r, il continuo di colore variabile e la risposta angolare su supporto comune.

I quattro file ESO completi e i due ritagli ampi sono conservati su H:. Il pacchetto con codice, DataLink e impronte è verificato su H: e K:. Per ripetere usare `python -I -S -B verifica.py <radice-fonti-BKL046> <scratch> <cartella-FITS> <riscontro-nuovo.json>`. I due replay hanno dato byte identici.

- [VPHAS+ DR2, riduzione e mappe di confidenza](https://cdn3.eso.org/sci/observing/phase3/data_releases/vphasplus_dr2.pdf)
- [DataLink NB_659](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2015-05-11T10:20:38.700)
- [DataLink r](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2015-05-11T10:20:45.120)
