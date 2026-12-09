# BKL-046 — fibre LVM DR20 e rapporti di riga nella Trifida

Il prodotto DAP pubblico su data.sdss.org contiene 1.754 fibre per l'esposizione 15922. I 663 centri di fibra nel quadrato di 15′ × 15′ sono stati associati a entrambe le tabelle di righe tramite gli identificativi. L'unione delle aperture nominali da 35,3″ di diametro include 13.345/16.641 punti campionati. La fibra 987 copre il centro catalografico, a 6,85″ dal suo centro. I due puntamenti FEROS ricadono nelle aperture nominali delle fibre 955 e 957, con distanze di 16,31″ e 1,75″. Le risposte spaziali e le epoche differiscono. [Formato DAP](https://data.sdss.org/datamodel/files/LVM_SPECTRO_ANALYSIS/DRPVER/DAPVER/TILEGRP/TILEID/MJD/EXPNUM/dap.html) · [Dati e qualità LVM DR20](https://www.sdss.org/dr20/lvm/data/)

| S/N minimo nelle tre righe | Parametrico | Non parametrico | Supporto comune |
| --- | ---: | ---: | ---: |
| 3 | 662 | 13 | 13 |
| 5 | 661 | 0 | 0 |
| 10 | 647 | 0 | 0 |

Nelle 13 fibre comuni a S/N ≥3, la mediana [N II] 6583/Hα è 0,430 per il metodo non parametrico e 0,451 per il parametrico. Le differenze del rapporto restano entro il 10% rispetto al metodo non parametrico su tutte le 13 fibre selezionate. La mediana [N II] 6583/6548 nel parametrico è 3,003 con dispersione numerica minima, coerente con un rapporto vincolato dal modello. Il metodo non parametrico fornisce 2,636 come mediana e non raggiunge S/N 5 simultaneamente su tutte e tre le righe in alcuna fibra.

I metodi condividono la stessa esposizione. La QA SDSS indica problemi maggiori per flusso assoluto e continuo di cielo. Il risultato documenta rapporti locali e supporto comune, e lascia aperti il confronto con integrazione diretta dallo SFrame e la calibrazione assoluta. I FITS DAP, la tabella e due repliche coincidenti sono archiviati su H: e K:. Zero avvii PixInsight e zero chiusure scientifiche.