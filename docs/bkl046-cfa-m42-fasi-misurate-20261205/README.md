# BKL-046 · Fasi CFA misurate sulle traiettorie stellari di M42

Le traiettorie comprendono 187 identificativi Gaia ritrovati nelle 16 pose CR2. La posizione sul sensore è ricostruita con la convenzione già usata per la fotometria: coordinate della griglia verde moltiplicate per due più mezzo pixel. Il controllo conta le quattro parità del pixel più vicino al centroide. Due repliche producono lo stesso rapporto.

| Condizione | Sorgenti che visitano tutte e quattro le fasi |
| --- | ---: |
| Centroidi nominali | 174/187 |
| Omettendo una posa alla volta | 169–174/187 |
| Stabilità rispetto a variazioni indipendenti di ±0,10 pixel per asse e posa | 151/187 |
| Stabilità rispetto a variazioni di ±0,25 pixel | 36/187 |
| Stabilità rispetto a variazioni di ±0,50 pixel | 0/187 |

Il test di stabilità richiede, per ogni fase, almeno una posa la cui parità resti fissa sotto tutte le variazioni ipotizzate. È un limite conservativo. I margini sono scenari di sensibilità, senza calibrazione come errore reale del centroide. L'inversione e lo scambio degli assi conservano la numerosità delle fasi nelle misure. La parità del centroide descrive il dither; la copertura e la conservazione del flusso dopo Drizzle richiedono le trasformazioni e i pesi reali, oltre alla prova nativa.

Il verificatore riceve la directory NumPy, il rapporto Gaia originale con impronta fissata e un percorso di output nuovo. Nessun avvio PixInsight.
