# BKL-046 · Trasferimento del colore strumentale DECam fra campi (v326)

Ho stimato la pendenza tra Gaia BP−RP e DECam g−r usando esclusivamente le tre coppie NGC 1291, con centratura per esposizione. Le visite riusano le stesse 18 stelle. In NGC 253, cinque stelle scelte dall'hash dell'identificativo Gaia stimano il solo punto zero. Le sette rimanenti sono tenute fuori dal fit. Il riferimento a colore costante usa la media DECam delle medesime cinque stelle.

| Risultato sul campione escluso di NGC 253 | Valore |
|---|---:|
| Pendenza da NGC 1291 | 0,583 mag/mag |
| RMSE con pendenza trasferita | 0,097 mag |
| RMSE col riferimento a colore costante | 0,543 mag |
| MAE con pendenza trasferita | 0,090 mag |
| Errore assoluto massimo col modello | 0,151 mag |
| Sorgenti fuori dall'intervallo BP−RP di stima | 0/7 |

In tutte le 792 possibili selezioni di cinque ancore, la pendenza trasferita riduce la RMSE rispetto al riferimento costante. La RMSE mediana è 0,144 mag, con percentili 5 e 95 pari a 0,101 e 0,184 mag. Le selezioni si sovrappongono e descrivono la sensibilità a quali stelle stimano il punto zero. Sullo split primario, il miglioramento rispetto al riferimento si osserva anche in tutte le 18 varianti fra aperture, fondo e centratura.

Il riscontro riguarda un solo campo esterno e una sola coppia, con punto zero ricavato localmente, entro l'intervallo di colore campionato. Restano da verificare la calibrazione assoluta, il trasferimento su altre visite e la dipendenza da seeing e massa d'aria. La replica è identica al rapporto byte per byte. Sette famiglie restano incomplete. Nessuna prova nativa richiesta in questo incremento.
