# Digital StarGate · Conoscenza BKL-046 e BKL-051 v25

La v25 riconcilia 187 file su H con i Git blob di 32 commit pubblici dopo la v24. L'intervallo include 184 aggiunte e tre modifiche. Due verifiche indipendenti hanno ottenuto lo stesso rapporto con SHA-256 6922b11c0927a2f04782010f3a01d4e11d683c3324ee33e3ab820df882f43183.

| Ambito | Evidenza verificata | Verifica residua |
| --- | --- | --- |
| BKL-046 · 30 Dor A826 | 46 tabelle IFU archiviate. La prima posa ha tutti i 24 ingressi verificati. La seconda è associata al DATE-OBS del grezzo, conservando l'identificativo ESO. Preparazione, trasferimento e confronto delle cinque combinazioni sono collaudati con fixture e dati d'archivio. | Convergenza del modello del cielo, post-elaborazione delle quattro pose, confronto fra il cubo rigenerato e il cubo ESO e misura dell'effetto delle esclusioni con i prodotti reali. |
| BKL-046 · NGC 1850 | Fenditure Gemini B600 registrate sulle coordinate HST. La proiezione della scena MUSE e la sensibilità al fondo identificano i limiti del confronto Hα. La verifica geometrica esclude le aperture accessibili esaminate per GIRAFFE LR6, UVES, EFOSC2 e Gemini R400. | Spettro indipendente delle due sorgenti e verifica della risposta sul resto della banda F673N. Tre frame UVES restano inaccessibili per embargo. |
| BKL-051 · API-probe e F06 | Il controllo operativo continua a rilevare zero corrispondenze USB con la QHY695A nella VM. | Hardware osservabile, attestazioni e prova nel primo slot R4 ammesso. |
| R4 · Coordinamento e MARS | Il registro mantiene la prenotazione BKL-046, il processo PixInsight associato è presente e l'issuer MARS è fermo. | Riconciliazione verificata e transizione di produzione secondo il contratto. |

La matrice di riferimento conserva sette famiglie, 25 assi e 19 criteri Owner aperti, con zero chiusure scientifiche. La v25 riguarda il ramo pubblico delle evidenze.

- [Conoscenza v24](../DSG-conoscenza-BKL046-BKL051-v24-20261205/README.md)
- [Preparazione delle pose A826](../../project/bkl046-30dor-a826-scipost-ingressi-20261205/README.md)
- [Combinazione e confronto A826](../../project/bkl046-30dor-a826-finestra-combinazione-20261205/README.md)
- [Verifica della copertura UVES ed EFOSC2](../../project/bkl046-ngc1850-gemini-coordinate-corrette-20261205/copertura-rossa-uves-efosc.md)