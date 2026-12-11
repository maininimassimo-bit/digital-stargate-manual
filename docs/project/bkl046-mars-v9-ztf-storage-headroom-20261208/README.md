# BKL-046 · Capacità di O: per MARS v9 dopo il recupero dei FITS ZTF

Su DSG-Shared, cinque FITS di lavoro e sedici maschere ZTF sono state compresse in NTFS dopo aver verificato i membri degli archivi su H: e K:. Per ogni file sono stati controllati un solo collegamento, identità NTFS, lunghezza logica e SHA-256 prima e dopo la compressione. La rilettura indipendente conferma i 21 contenuti. Lo spazio allocato recuperato è pari a 269.228.544 byte. [FITS di lavoro](riscontro.json) · [Maschere](riscontro-maschere.json)

Il controllo delle 02:42 UTC misura 780.668.928 byte liberi su O:, a fronte di 698.503.168 richiesti dal modello degli artefatti tracciati. Il margine di 82.165.760 byte è limitato. Passano anche le soglie di RAM, commit e capacità del volume K:. Il calcolo usa le funzioni del launcher v9 fissato. Il registro canonico non è stato letto e il picco nativo non è stato misurato. [Preflight di capacità](preflight.json)

Il preflight va ripetuto dalla catena ammessa al momento dell'avvio. Gli ingressi voluminosi del lavoro offline successivo possono essere preparati sullo storage H:, per conservare il margine di O:. Non è stata richiesta l'ammissione R4.