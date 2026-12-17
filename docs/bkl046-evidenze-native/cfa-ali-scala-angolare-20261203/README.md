# BKL-046 — ali CFA alla stessa scala angolare

Il replay rilegge le pose CFA originali, riproduce il risultato di riferimento e restringe il test alle stelle con associazione Gaia isolata. Mappa i centri dei pixel alla loro separazione sferica dalla stella. La scala misurata lungo i due assi è circa 2,725″/px su IC 1805 e 1,995–1,998″/px su M8–M20. Nel secondo campo usa la soluzione collegata al sottoinsieme isolato e conserva il rifiuto del controllo globale della soluzione di lastra.

La misura usa un’ala tra 12″ e 16″, il flusso totale entro 16″ e il fondo mediano tra 24″ e 28″. Il controllo incrociato cambia separatamente apertura e anello rispetto al confronto fra 6 e 8 pixel. Restano 168 misure appaiate su 21 stelle di IC 1805 e 158 su 21 stelle di M8–M20.

| Campo | Frazione d’ala mediana con maschere angolari, intervallo fra parità | Variazione appaiata mediana cambiando soltanto l’apertura | Variazione appaiata mediana cambiando soltanto il fondo |
| --- | ---: | ---: | ---: |
| IC 1805 | 17,01–22,09% | +9,63 a +11,44 punti percentuali | −0,60 a −0,25 punti percentuali |
| M8–M20 | 1,19–2,81% | 0,00 punti percentuali in mediana per tutte le parità | +0,04 a +0,06 punti percentuali |

Nel campo IC 1805 l’apertura angolare intercetta una parte più interna del profilo rispetto alla vecchia apertura in pixel. Su M8–M20 le regioni sono molto simili. Il confronto quantifica questa dipendenza sulla stessa ricostruzione bilineare. Restano fuori la pesatura frazionaria sul bordo, un fondo indipendente, l’equivalenza delle risposte dei sensori e la replica nativa. Le misure definitive non possono essere dedotte da questi due soli campi.

Per riprodurre usare verifica.py con il nome del campo e gli argomenti del replay originale. I rapporti compressi conservano le righe per stella, calibrazione e parità.
