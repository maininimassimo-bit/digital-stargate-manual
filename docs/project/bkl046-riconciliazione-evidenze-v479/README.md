# BKL-046 — Rendiconto v479 delle evidenze e dei criteri residui

Il rendiconto aggiorna le evidenze dopo la riapertura di BKL-046 con la PR #586. Conserva i conteggi della matrice ereditata di 4.920 requisiti e 14.521 criteri di tracciamento. Controlla singolarmente gli identificativi e gli stati dei 25 assi in sette famiglie e dei 19 criteri finali Owner, tutti ancora aperti. Il confronto non costituisce una nuova verifica semantica dei singoli 14.521 criteri.

| Ambito | Evidenza aggiunta | Riscontro ancora necessario |
| --- | --- | --- |
| FILTER_COLOR/2 | Cinque tracciati della risposta. Nessuno soddisfa il criterio prospettico su tutte le verifiche di NGC2207. | Limiti misurati delle risposte, campi indipendenti e controllo congiunto di banda, rivelatore e PSF. |
| FILTER_COLOR/4 | NGC1365 12/12 sulle pose d'archivio. NGC2207 7/16 con la media DELVE e 10/16 con le migliori pose DELVE disgiunte. | Riferimenti a calibrazione indipendente, altre coorti e misura nativa nello stesso dominio. |
| DIFFUSE_BACKGROUND/2 | La correzione totale DECam rientra nel 5% in 23/24 ritagli misurabili. La separazione delle due componenti riesce in 0/24 con una posa distinta e 24/24 con il bersaglio esatto. | Calibrazione indipendente del rivelatore a più livelli misurati e verifica nativa di separazione e recupero del segnale. |

La catena MARS v478 ha superato i collaudi offline e le revisioni. L'elevazione è terminata prima di eseguire Inspect. Servono l'ispezione reale, il collaudo osservato della sola sonda con ricevuta terminale e l'ammissione separata di R4 prima di PixInsight.

Il riscontro GitHub rileva sette incrementi con gli stessi byte dell'archivio. La destinazione privata candidata non esponeva release al controllo. Resta necessaria una decisione sulla platea e sul perimetro dei pacchetti misti, seguita dalla rilettura e dal ripristino dai byte trasferiti. La conoscenza intermedia rimane distinta dalla baseline finale.

Per riprodurre usare Python in modalità isolata, i tre ZIP fissati dal protocollo, i sette incrementi e le ricevute custoditi sullo storage fisico. La replica è identica. Nessun criterio è stato promosso e nessuna famiglia scientifica è stata chiusa.
