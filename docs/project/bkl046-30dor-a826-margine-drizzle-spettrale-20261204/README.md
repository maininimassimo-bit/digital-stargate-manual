# BKL-046 · 30 Dor A826 · Margine spettrale del drizzle

Il cubo ESO A826 ha asse lineare AWAV con passo di 1,25 Å. Il log originale registra pixfrac spettrale 0,6 e ricerca nella cella centrale e nelle celle adiacenti. Il sorgente pubblico MUSE 1.6.2 assegna i campioni alla cella più vicina e pesa la sovrapposizione fra campione e voxel. Con questi parametri il contributo di peso positivo ha raggio 1,00 Å. Conservare tutti i candidati visitati richiede un margine di 1,875 Å per lato rispetto ai centri dei piani estremi. Tenere fissa la griglia del cubo completo è parte di questa condizione. [Cubo ESO A826](https://dataportal.eso.org/dataPortal/file/ADP.2016-07-14T14-17-17.826) · [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/)

Sul riferimento AIP sono stati confrontati tutti i candidati spettrali nei dieci piani con centro compreso tra 6563 e 6575 Å. Una seconda formula, basata sull'intersezione esplicita degli intervalli, ha riprodotto i pesi.

| Margine per lato | Esito sui piani estremi |
| --- | --- |
| 0 Å | Persi 790 e 835 candidati con peso spettrale positivo |
| 1,00 Å | Tutti i contributi di peso positivo conservati. Esclusi 773 e 757 candidati a peso nullo nella ricerca |
| 1,875 Å | Tutti i candidati visitati conservati, con gli stessi indici e pesi |

Il controllo usa solo la dimensione spettrale con i campioni validi del riferimento AIP. I pesi spaziali, la selezione dei raggi cosmici, il trattamento delle maschere del cubo e i metadati delle tabelle restano da confrontare con la ricetta completa. Il margine non stabilisce la parità del drizzle A826. Due esecuzioni hanno prodotto lo stesso SHA-256 0b95769a79234b9db4ba83e7b872e777346405af88aa291e92f52100d757d7e2. [Set di test AIP](https://data.aip.de/projects/musepipeline.html)

[Script](verifica.py) · [Riscontro](riscontro.json)
