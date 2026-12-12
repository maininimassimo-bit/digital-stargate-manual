# BKL-046 · ZTF e copertura MARS DR2 s08

Il controllo usa due FITS ZTF r archiviati, campi 408 e 282, entrambi su CCD 08, quadrante 1. Verifica gli SHA-256 dei due FITS, del catalogo s08 e dei verificatori precedenti. Estende il precedente controllo in banda R da 33 × 33 a 129 × 129 punti e a tutte e cinque le bande.

Per il campo 408, vicino a Orion, tutti i 16.641 punti sono coperti in ogni banda. Due tessere per banda coprono individualmente l'intero reticolo, con almeno 718 pixel di margine. Il rapporto di campo calcolato con la radice del determinante è compreso fra 31,86 e 32,62 per queste tessere e resta compatibile con il filtro anche usando le scale dei due assi. Per il campo 282, vicino a M20, nessun punto risulta coperto in s08.

Il wrapper installato di AstrometricRegistration usa la risoluzione moltiplicata per il lato minore in pixel, un margine di 16 pixel e, per i singoli frame, un rapporto di riferimento fra 6/1,05 e 60/0,95. Il protocollo stima la risoluzione dai WCS archiviati. La coppia è utile per distinguere copertura e dimensione del campo nel collaudo futuro. L'ammissibilità effettiva dipende dalla catena SPFC/MGC, dalle maschere ZTF e dal binding revisionato. Il controllo era offline, con zero esecuzioni native e zero chiusure scientifiche.

Per riprodurre, passare a verifica.py il verificatore del catalogo, il verificatore a cinque bande, l'archivio s08, acquisizione.json della coppia ZTF, la directory dei FITS, le dipendenze Python, protocollo.json e un percorso di output assente. [Verifica precedente a cinque bande](../mars-dr2-geometria-cinque-bande-20261203/README.md)
