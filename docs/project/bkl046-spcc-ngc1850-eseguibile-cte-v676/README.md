# BKL-046 · Esecuzione di hst1pass sui FITS di NGC 1850

I FITS originali del 2010 nei tre filtri si fermano tutti davanti a SUBARRAY=T con APERTURE=UVIS2. hst1pass riconosce il caso come subarray definito dall'utente, restituisce 0, ma non scrive alcun catalogo. Il blocco è riprodotto nell'eseguibile ottenuto dal sorgente originale STScI. Correggere questo limite richiede una procedura che conservi il legame con la geometria misurata in v674.

## Controllo a pieno formato

Lo stesso binario ha prodotto 6.560 righe dal FLT e 6.455 dall'FLC della stessa posa ICZA01BBQ del 2015. Le tre stelle hanno una controparte unica entro un pixel in entrambi i cataloghi. Per la più debole la fotometria PSF nel FLT passa da −9,753 a −9,813 magnitudini mediante il termine tabellare. L'FLC dà −9,805 magnitudini e la colonna tabellare resta uguale a quella grezza. La differenza fra m del FLT e m dell'FLC è 0,052 magnitudini, circa +4,91% nel flusso FLC. Il confronto di apertura v673 sulla stessa posa aveva dato +5,04%.

È un controllo di esecuzione e di scala, con un modello PSF F621M usato come approssimazione per F656N. La libreria STDPSF verificata non elenca F502N, F656N né F673N. Per tentare l'avvio sui file 2010 sono stati usati modelli vicini come ingressi di prova. Nei due controlli a pieno formato il runtime ha segnalato eccezioni floating point aggregate. L'analisi ha verificato righe finite e le tre corrispondenze, mantenendo lo scope di controllo.

## Riproduzione

GFortran 15.2.0 WinLibs è stato estratto in un percorso locale dedicato. La compilazione con collocazione statica delle grandi matrici produceva un PE che Windows non caricava. Il sorgente è stato compilato senza modifiche con la riserva di stack indicata nel manifest e con le matrici locali su stack. Il manifest fissa archivi, binario, input, argomenti e hash dei risultati. I log, i due cataloghi e i file originali sono archiviati su H. Due esecuzioni del verificatore sui risultati archiviati hanno dato lo stesso JSON.

Il test non modifica gli header originali e non applica una correzione ai FITS del 2010. Nessuna prova PixInsight avviata e nessun criterio scientifico chiuso.

[Sorgente hst1pass](https://github.com/spacetelescope/hst_notebooks/blob/a797e9f000dec7cac9b66bc0ab982cc95fcf1fab/notebooks/WFC3/point_spread_function/hst1pass.2026.03.24_v2b.F) · [Libreria PSF STScI](https://www.stsci.edu/~jayander/HST1PASS/LIB/PSFs/STDPSFs/WFC3UV/) · [Confronto FLT/FLC v673](../bkl046-spcc-ngc1850-coppie-cte-v673/)
