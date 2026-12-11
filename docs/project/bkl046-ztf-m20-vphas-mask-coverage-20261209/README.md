# BKL-046 — Copertura della maschera indipendente VPHAS+ per M20

Il test usa gli stessi 154 centri delle celle ZTF in coordinate celesti. Verifica le impronte delle due immagini VPHAS+ in NB659 e r SDSS e delle mappe di confidenza abbinate. Per ciascuna cella campiona 25 posizioni predefinite, con pixel finiti, stesso CCD nelle due bande e confidenza almeno 90. Le immagini VPHAS+ sono indipendenti dalle visite ZTF usate per la stima del fondo. [Descrizione delle bande VPHAS+](https://www.vphasplus.org/survey.shtml)

Il candidato prevedeva due graduatorie. Una usa NB659 e l’altra il residuo della regressione NB659 su r. Le due graduatorie normalizzano i valori per CCD. La regressione di riferimento usa solo campioni VPHAS+ e ripete la stima dopo l’esclusione dei residui oltre tre deviazioni assolute mediane scalate. Otto CCD soddisfano i requisiti della regressione.

| Verifica | Misurato | Minimo |
| --- | ---: | ---: |
| Celle con almeno 20 campioni qualificati, su 154 | 115 (74,68%) | 124 (80%) |
| Celle qualificate per settore | 36, 21, 26, 32 | 24 in ciascun settore |

Il riferimento non supera il controllo di copertura. Mancano almeno nove celle complessive e almeno tre nel settore con 21 celle. Il protocollo non ha costruito la maschera da applicare alla stima ZTF. Resta da reperire una coppia VPHAS+ con copertura complementare sullo stesso supporto e ripetere il controllo. Il residuo NB659 su r è un indicatore morfologico candidato. La conversione a flusso di riga resta fuori dal riscontro.

Per replicare, eseguire `misura.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo, della prova con maschere note e della prova SHASSA, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `0d82555de5e2d8aac8068eff36d6e454802ece14767a2487e0efed2e7ef67ac7`.
