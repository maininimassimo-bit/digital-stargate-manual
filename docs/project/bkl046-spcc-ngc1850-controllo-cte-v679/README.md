# BKL-046 · Riscontro Y-CTE sul RAW del 2015

Il nucleo CTE v678 è stato eseguito sui dati reali di ICZA01BBQ. Il confronto con l'FLC MAST mostra un accordo entro **0,00008 punti percentuali** sulle due aperture a 3 pixel che superano il controllo DQ in entrambi i prodotti.

| Gaia DR3 | Aumento del segnale netto FLC/FLT MAST | Aumento previsto dal nucleo CTE |
| --- | ---: | ---: |
| 4661271072268077952 | +2,03098% | +2,03103% |
| 4661271076597871488 | +5,04244% | +5,04237% |
| 4661271076629345152 | Esclusa (DQ) | Esclusa (DQ) |

## Metodo e perimetro

Sono state selezionate 51 colonne complete dell'amplificatore C. La conversione RAW→RAZ usa il riferimento BIAC e il valore di overscan ottenuto dalla funzione resistente di HSTCAL su 55.377 campioni. Il valore misurato dopo BIAC è −0,56729 DN. Sono stati usati la tabella, l'epoca, il numero di iterazioni e il parametro di rumore registrati nell'FLC. Il replay calcola la differenza di carica del nucleo separato e la rimappa nella scala del FLT usando la differenza fra dark standard e dark corretto, il flat e PHTRATIO. Il termine di overscan nella calibrazione finale è approssimato dalla differenza fra i livelli medi BIASLEVC dei prodotti.

Il confronto a livello di singolo pixel conserva uno scarto mediano di circa −0,065 e⁻, con intervallo P5–P95 da −0,099 a −0,033 e⁻. L'accordo sulle aperture usa la differenza locale rispetto allo stesso sottoinsieme DQ=0 dell'anello. L'uscita resta un controllo di fotometria differenziale su una posa, senza equivalenza pixel per pixel della pipeline completa. La prova non corregge i RAW del 2010. In quelle pose l'archivio riporta BIACFILE e PCTETAB N/A, quindi serve una scelta documentata dei riferimenti e un controllo della porzione di colonna mancante prima di applicare il nucleo.

## Riproduzione

Passare al verificatore la radice delle evidenze, la cartella v679, una cartella locale con le due DLL dagli hash fissati e la cartella delle dipendenze Python. Il sorgente C del bridge di overscan è archiviato con la DLL su H. Per ricompilarlo aggiungere il file numrec.c del medesimo commit HSTCAL e usare GCC 15.2.0 con i flag indicati. Due esecuzioni hanno dato lo stesso JSON. Nessun criterio scientifico chiuso.

[Sorgente della conversione RAW→RAZ](https://github.com/spacetelescope/hstcal/blob/733bd3e2ff44ecab9721f33b52e7157a1f1eeca7/pkg/wfc3/lib/wf3cte/wf3cte.c) · [Nucleo v678](../bkl046-spcc-ngc1850-nucleo-cte-v678/) · [Misure FLT/FLC v673](../bkl046-spcc-ngc1850-coppie-cte-v673/)
