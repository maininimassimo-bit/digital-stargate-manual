# BKL-046 · Sensibilità spaziale del trasferimento dei residui DECam

Il controllo usa gli errori appaiati fuori campione del [confronto con quattro esposizioni](BKL-046-MARS-DECAM-REPLICA-RESIDUI-v1.md). Prima dell'esecuzione sono stati fissati blocchi spaziali di lato 2, 3 e 4 tessere, due origini per scala e 8.000 repliche per partizione. Ogni replica ricampiona blocchi interi e confronta l'RMSE del trasferimento affine con quello della predizione costante. Le due esecuzioni hanno prodotto gli stessi byte.

Con esclusione Gaia a 6 arcsec, Orion mostra un miglioramento puntuale del 18,3% su 61 tessere. Il segno resta positivo escludendo un blocco alla volta. L'inviluppo dei percentili 2,5 e 97,5 sulle sei partizioni va da −15,6% a +59,3%. In M20 il trasferimento peggiora l'RMSE del 3,0% su 62 tessere, con inviluppo da −20,8% a +7,1%. Anche senza maschera, gli inviluppi di entrambi i campi comprendono lo zero.

Il ricampionamento è condizionato ai modelli già stimati. L'inviluppo descrive la sensibilità alle partizioni e non fornisce un intervallo di confidenza per nuove esposizioni. Restano aperti un riferimento diffuso indipendente, il bilancio d'incertezza e la prova nativa. Nessuna chiusura scientifica.

- SHA-256 archivio H di `BKL046-MARS-DECam-residui-incertezza-v1.zip` `924ab32a8064a14dbc3691cdc710dd15da07cc120dcd23275c8225c15ed680e5`
- SHA-256 riscontro `0e86ffe7871c442372a806ad955c6712e1aad0e0957ce557de20b1cfbc693843`
