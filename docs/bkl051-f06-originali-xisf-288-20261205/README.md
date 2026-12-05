# BKL-051 F06 · Collegamento agli originali XISF per la proposta a 288 slot

Il verificatore usa il CSV fissato, controlla l'ordine dei blocchi, durata, pause, configurazione, riconnessione e disgiunzione delle sessioni. Per ogni slot lega il nome originale, l'impronta integrale e l'impronta dell'header. Rilegge le attestazioni dichiarate e i due log usando la catena originale fissata. Usa il lettore XISF già collaudato per layout, impostazioni, data di posa e dimensione del blocco pixel.

Su due serie sintetiche, 288 header e 288 stream completi sono stati verificati con rapporto identico. Il banco ha respinto sei casi, fra cui quartetto assente, braccio di riconnessione alterato, durata difforme, riuso del nome o dell'impronta e header alterato nel supplemento.

L'interfaccia riceve CSV, piano dei parametri, telemetria, cartella degli XISF, cartella dei cinque documenti sorgente e percorso di rapporto nuovo. I valori del banco sono sintetici. Il riscontro non autentica la camera o gli orologi, non modifica il piano congelato e non certifica l'acquisizione su camera. Il controllo degli intervalli fisici del monitor è un passaggio distinto. [Verificatore temporale](../bkl051-f06-provenienza-temporale-288-20261205/README.md)
