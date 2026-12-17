# BKL-051 F06 · Influenza del bias CAL-074 nella stima aggregata

Il banco rilegge i dieci XISF bias originali. In ciascuna delle otto repliche lascia fuori una posa di riferimento e calcola due stime sugli stessi sette bias comuni, aggiungendo CAL-074 a una stima e CAL-075 all'altra. Ripete con media e mediana per pixel. Le stime sono in memoria e non diventano master operativi.

| Metodo e ottavo bias | RMS mediano dei residui su blocchi 64×64 | Scarto mediano nelle prime 64 righe |
|---|---:|---:|
| Media con CAL-074 | 0,606 ADU | −1,853 ADU |
| Media con CAL-075 | 0,465 ADU | +0,199 ADU |
| Mediana con CAL-074 | 0,576 ADU | −1,511 ADU |
| Mediana con CAL-075 | 0,468 ADU | +0,163 ADU |

Gli scarti regionali sono misurati sul residuo della posa riservata rispetto alla media del suo residuo sull'intero frame. Il passaggio da CAL-075 a CAL-074 cambia la stima nelle prime 64 righe di 2,079 ADU con la media e di 1,695 ADU con la mediana. Con questi otto frame, la mediana attenua l'impronta di CAL-074 e lascia un residuo per riga chiaramente osservabile nelle pose riservate.

La scelta di CAL-075 è un confronto a pari numerosità per il caso osservato. Le otto repliche riusano molte delle stesse acquisizioni e non stabiliscono una regola di esclusione, la causa strumentale o una correzione di produzione. La calibrazione resta da qualificare con acquisizioni controllate e ripetute. Nessun master è stato scritto e nessun nuovo avvio PixInsight è stato eseguito.

Le due esecuzioni hanno prodotto lo stesso SHA-256, 4AE27A2571E7049DDE9473D0E19C3A2517A4F1B75EA275089573B712A6C4A2BA.
