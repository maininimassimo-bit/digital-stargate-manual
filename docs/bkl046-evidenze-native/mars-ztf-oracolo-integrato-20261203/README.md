# BKL-046 · ZTF, protocollo appaiato FITS per la futura prova MARS

Il protocollo integra la rilettura FITS vincolata per impronta, il controllo dell'encoding e del WCS, la misura della registrazione dai pixel, la stima del guadagno, la fotometria ad anello e le statistiche del fondo su quattro griglie sfalsate. Le soglie in protocollo.json valgono esclusivamente per le prove numeriche qui dichiarate.

La replica usa Orion e M20 archiviati come ingressi SCI e genera FITS checksummed con una codifica di test fissa. Nel primo caso, con guadagno +2% e fondo +64 DN, il guadagno mediano misurato è 2,0000% in entrambi i campi e la traslazione mediana è inferiore a 0,001 pixel. Nel secondo caso, con traslazione orizzontale di 0,1 pixel e guadagno zero, il WCS rimane identico. Il lettore recupera 0,1000 pixel e guadagno mediano circa zero. La differenza di fondo in DN è misurata sui valori esportati e può includere l'effetto del guadagno.

Per la prova nativa servono la custodia del riferimento post-SPFC, la copia trattata con MGC a partire dallo stesso stadio, la mappatura DN verificata a quello stadio e i riferimenti R4 della sessione ammessa. I FITS del collaudo sono sintetici e partono dallo stadio SCI d'archivio. Il protocollo descrive le misure e i controlli da portare in revisione. Nessuna ammissione o esecuzione nativa è stata richiesta.

Per riprodurre usare verifica.py con radice degli archivi H:, dipendenze Python, protocollo.json, directory temporanea locale con spazio per quattro FITS, lettore confronta.py originale, verificatore subpixel originale e output assente. [Controllo subpixel](../mars-ztf-oracolo-registrazione-20261203/README.md)
