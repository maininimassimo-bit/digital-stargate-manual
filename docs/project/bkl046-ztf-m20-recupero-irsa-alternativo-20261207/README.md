# BKL-046 · Ripetibilita sulle cinque coppie M20 ZTF ampliate

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Sono stati recuperati tutti e nove i prodotti mancanti dall'API pubblica IRSA ripetendo le richieste con ritagli che coprono lo stesso cerchio stellare. Il controllo ha verificato ID CCD, campo, filtro, epoca, zero point e integrita dei FITS. Sono complete le dieci visite e le cinque coppie originali. Quattro coppie hanno 31 stelle appaiate e una ne ha 30; 30 sorgenti sono comuni a tutte le coppie. Fonte: [API immagini ZTF di IRSA](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html).

| Metodo | Scarto assoluto mediano fra visite | Dispersione assoluta mediana dopo centratura |
| --- | ---: | ---: |
| PSF empirica | 0,030–0,063 mag | 0,037–0,058 mag |
| PSF gaussiana | 0,038–0,051 mag | 0,022–0,037 mag |

La gaussiana riduce la dispersione dopo centratura in cinque coppie su cinque, e lo scarto assoluto prima della centratura in tre su cinque. In M20 lo scarto mediano firmato gaussiano non supera 0,050 mag in valore assoluto. La prima coppia di Orione mostrava 0,231 mag con lo stesso criterio stellare. Il confronto riguarda la ripetibilita temporale sulle stelle isolate di questi campi. Restano aperti l'accuratezza assoluta, il ruolo separato di profilo e zero point, e il confronto PixInsight.

Riproduzione con Python 3.12 e OPENBLAS_NUM_THREADS=1: passare a misura.py la cartella dell'archivio BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207, la cartella fonti di BKL046-ZTF-M20-PSF-Stelle-Reali-20261207 e questa cartella. I FITS recuperati sono conservati nelle quattro sottocartelle di acquisizione. Il controllo di fondo M20 originale viene riprodotto per intero prima del confronto stellare. Due esecuzioni hanno prodotto gli stessi byte.