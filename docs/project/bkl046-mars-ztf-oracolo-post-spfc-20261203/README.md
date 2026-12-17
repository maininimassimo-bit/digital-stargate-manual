# BKL-046 MARS — Rilettura numerica su riferimento post-SPFC

I due soggetti MARS v13 verificati nello staging identificano l'operazione BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001. La prova scientifica appaiata Orion/M20 richiede un binding distinto dopo la qualifica del launcher.

Questo adattatore mette alla prova il passaggio fra gli ingressi FITS d'archivio e il riferimento numerico post-SPFC. Per ciascun campo richiede tre prodotti distinti con impronta e dimensione: riferimento post-SPFC in DN, esportazione identità dello stesso stadio e trattamento a partire da quello stadio. Il FITS di riferimento deve riprodurre la geometria dei dati d'archivio. L'esportazione identità deve coincidere in float32 con l'encoding dichiarato del riferimento post-SPFC. Rimangono i controlli FITS, WCS, registrazione dai pixel, fondo e fotometria del lettore integrato.

Nella fixture sintetica la trasformazione post-SPFC è +1,25% e +48 DN. Al trattamento successivo si applicano +2% e +64 DN. Il lettore recupera +2,0000% in entrambi i campi e uno spostamento mediano inferiore a 0,001 pixel. Rifiuta l'identità d'archivio, uno stadio errato, l'impronta di riferimento alterata e il riuso della stessa esportazione per identità e trattamento.

Le due esecuzioni hanno prodotto JSON identici su H:. SHA-256 `ffff9b8620ef4d90691ab75281ec14a35484c30e6153c5c80e94eee803665512`. Il controllo è numerico. La prova nativa richiederà ancora custodia R4, attestazione della conversione DN, controlli per campo e revisione del piano scientifico. Nessun avvio PixInsight o chiusura scientifica.
