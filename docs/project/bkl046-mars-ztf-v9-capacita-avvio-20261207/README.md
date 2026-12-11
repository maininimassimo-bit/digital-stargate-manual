# BKL-046 MARS/ZTF v9, capacita di avvio

Il controllore verifica RAM disponibile, margine di commit e spazio per i file previsti prima della richiesta R4. Il padre ripete il controllo prima di richiedere e prima di consumare il permesso. Su O: il calcolo usa i limiti degli artefatti tracciati, arrotondati alla granularita del volume. Su K: considera quattro record R4, ognuno entro il limite di lettura verificato. Il registro e l'area di lavoro si verificano separatamente.

Il campione a riposo soddisfa i limiti di 8 GiB di RAM disponibile, 12 GiB di commit disponibile e lo spazio dei file rilevati. I controlli negativi fermano l'acquisizione se manca spazio per il registro e fermano il dispatch se il margine scende prima del permesso o del consumo.

Il conteggio non comprende i temporanei interni di PixInsight o un picco di memoria misurato sotto carico. Nessuna ammissione canonica o chiusura scientifica.

Riferimenti Windows. [GetPerformanceInfo](https://learn.microsoft.com/windows/win32/api/psapi/nf-psapi-getperformanceinfo) · [GetDiskFreeSpaceW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdiskfreespacew)
