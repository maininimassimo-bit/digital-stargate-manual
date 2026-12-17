# M20 ZTF · Trasferimento della larghezza gaussiana stimata in Orione

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Il confronto sulle dieci visite e le cinque coppie M20 è riprodotto integralmente. Sul campione comune di 30 stelle, il fattore esterno 1,05 viene dalla mediana dei 16 fattori delle partizioni di Orione. Il fattore locale viene scelto per visita con la perdita mediana dei timbri di 15 stelle e misurato sulle altre 15. Le due partizioni spaziali sono ripetute separatamente su RA e Dec. Posizioni, maschere, fondo e zero point rimangono fissati.

| Confronto con la FWHM del log | Migliora lo scarto assoluto mediano tra visite | Migliora la dispersione mediana dopo aver rimosso l'offset di coppia |
| --- | ---: | ---: |
| Fattore esterno di Orione, 30 stelle | 2/5 coppie | 3/5 coppie |
| Fattore locale, 15 stelle riservate | 6/20 combinazioni coppia e partizione | 10/20 combinazioni coppia e partizione |

Il fattore esterno riduce la perdita mediana del timbro in 8 visite su 10, mentre il P90 dopo centratura migliora in 2 coppie su 5. Migliorare i residui spaziali del modello non garantisce quindi una scala fotometrica più ripetibile. I fattori locali scelti vanno da 0,95 a 1,15 volte la FWHM del log. Le partizioni riusano stelle e visite e non sostituiscono un campione di validazione più ampio. Restano aperti la calibrazione assoluta, il ruolo separato della posizione nel rivelatore e il confronto PixInsight nativo.

Per riprodurre, passare a larghezza-m20.py le directory del censimento M20, delle fonti M20 iniziali, del recupero delle visite M20 e della larghezza stimata su Orione. Due esecuzioni hanno prodotto lo stesso JSON.
