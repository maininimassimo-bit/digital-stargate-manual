# BKL-046 · Scadenza R17-01 sotto contesa CPU

Il banco parte dal sorgente fissato della scadenza R18 R2. Mantiene l'uscita dall'handle originale, la verifica dei tre record e il rifiuto di RELEASE anche dopo l'uscita a zero del padre. L'adattamento osserva separatamente se il testimone ha raggiunto il marcatore e rileva la scadenza anche quando il marcatore manca. Era necessario perché una prima esecuzione sotto contesa si era fermata attendendo quel marcatore.

Il controller e i suoi figli ereditano l'affinità per un solo processore logico. Nei sei casi con contesa, due processi di carico aggiuntivi usano lo stesso core. Il banco verifica che abbiano consumato insieme più della metà del tempo di CPU disponibile durante la finestra misurata. Li ferma dopo aver ricevuto la conferma di chiusura del job e prima delle verifiche di rilascio. I casi con e senza carico sono alternati. [Affinità dei processi Windows](https://learn.microsoft.com/en-us/windows/desktop/api/winbase/nf-winbase-setprocessaffinitymask)

| Regime di prova | Campioni | Riprese confermate | Marcatore raggiunto | Ritardo mediano di chiusura | Massimo osservato |
| --- | ---: | ---: | ---: | ---: | ---: |
| Senza carico aggiuntivo | 6 | 6 | 6 | 8,88 ms | 9,24 ms |
| Due processi in contesa | 6 | 6 | 0 | 53,81 ms | 58,71 ms |

Il budget sperimentale è 2,5 secondi, a partire dal trasferimento BIND_ORIGINAL. Il ritardo è misurato tra la scadenza monotona prevista e la chiusura dell'handle del job nel custode. Nei dodici casi è stato osservato l'arresto del testimone senza effetto, con il rilascio respinto e la prenotazione trattenuta. Il marcatore non raggiunto in contesa segnala che un budget di startup deve essere qualificato con il carico previsto. Il massimo osservato non è un vincolo superiore garantito per PixInsight o per altri carichi. Nessuna modifica persistente di affinità, nessuna ammissione canonica e PixInsight chiuso.

Da copia estratta su DSG-Shared, circa due minuti, con Python:

    python -I -S -B collauda-carico.py replica.json O:\dsg-shared-runtime-v3

I ritardi misurati e l'arrivo al marcatore possono variare. I criteri di replica sono uscita dall'handle originale, nessun effetto, rilascio respinto e prenotazione trattenuta.
