# BKL-046 — Trasferimento del fondo interpolato a M8/M20

Il confronto riusa l'interpolazione temporale di IC 1805 sulle 27 coppie a scala unitaria di M8/M20. Usa gli orari DATE-OBS, la stessa correzione relativa e gli stessi sei gruppi di verifica. In 25 coppie si trovano due pose ai lati del bersaglio, distinte dal riferimento. In due coppie il metodo si astiene.

| Criterio | M8/M20 | IC 1805 |
| --- | ---: | ---: |
| Piano interpolato migliore dell'offset sul campo intero | 8/25 | 37/70 |
| Criterio superato in entrambe le parità e su tutti i bordi | 1/25 | 4/70 |
| Verifiche sintetiche di preservazione con modello congelato | 350/350 | 980/980 |

Su M8/M20 la mediana dei residui mediani sul campo intero è 1,112 ADU con il piano e 1,160 ADU con l'offset. L'unica coppia che supera tutti i gruppi è riferimento 8 e bersaglio 5. È anche l'unica coppia che supera il confronto diagnostico con fit diretto fra le stesse 25.

I due campi hanno camere e sequenze distinte. In ciascun campo più coppie condividono le pose. I controlli sintetici dimostrano la conservazione del segnale aggiunto dopo la stima, con maschera fissata. Il metodo richiede una posa successiva e il buon esito sui residui locali rimane raro nei due campioni. La calibrazione assoluta del fondo e l'esecuzione nativa restano aperte. Zero chiusure scientifiche.
