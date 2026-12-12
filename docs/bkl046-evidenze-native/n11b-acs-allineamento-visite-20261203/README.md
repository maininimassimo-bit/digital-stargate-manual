# BKL-046 · Allineamento delle visite HST ACS di N11B

Il confronto riguarda le visite 01 e 02 del programma HST GO-9419. Usa i ritagli SCI/WHT e le curve di risposta già congelati per F550M, F658N, F660N e F814W. La stima usa due riquadri del continuo F550M. Altri due riquadri F550M e quattro F814W verificano la stima indipendentemente dal fit.

La traslazione campiona la visita 02 a un offset di (−4,985, −4,915) pixel nel sistema di riferimento della visita 01, pari a 0,350″. La correlazione del continuo migliora in cinque dei sei riquadri di verifica. Nel riquadro F814W rimanente la correlazione passa da −0,0012 a −0,0149.

A velocità assunta di 300 km/s, il divario assoluto fra le visite è valutato tenendo fissi interpolazione bilineare e supporto comune per ciascuna apertura.

| Raggio | Divario prima | Divario dopo | Riduzione | Segno Hα dopo |
| --- | ---: | ---: | ---: | --- |
| 3″ | 9,32 × 10⁻¹⁶ | 2,00 × 10⁻¹⁶ | 78,5% | Negativo in entrambe |
| 5″ | 1,83 × 10⁻¹⁶ | 1,62 × 10⁻¹⁶ | 11,9% | Positivo in entrambe |

Questa prova quantifica la sensibilità del contrasto al disallineamento locale. Restano da verificare la PSF, le incertezze e la scala assoluta del flusso. Il rapporto registra zero esecuzioni native.

Gli ingressi e il loader congelato sono descritti nel [rapporto sulla copertura ACS](../n11b-acs-continuo-halpha-20261203/). `verifica.py` accetta, nell’ordine, directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell’archivio fisico che contiene il rapporto precedente.
