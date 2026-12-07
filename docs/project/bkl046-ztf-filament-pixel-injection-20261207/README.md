# BKL-046 · Iniezioni di filamenti nei pixel ZTF prima della stima del fondo

Il test usa le otto immagini scientifiche processate da ZTF e le otto maschere DQ congelate. Si iniettano filamenti gaussiani ellittici prima di calcolare la mediana delle celle da 64 px. La posizione del profilo viene trasferita tramite la WCS locale di ciascuna cella. La prova verifica il termine incrociato della linearizzazione WCS e riproduce le 1187 celle comuni di Orione e le 56 di M20. Il profilo ha sigma longitudinale di 180 px e angolo di 30°. I casi variati sono sigma trasversale 24, 64 o 160 px, picco 4 o 16 DN e posizione centrale o prossima al limite a basso X del supporto.

La copertura usa la somma del profilo valutato ai centri cella entro l'ellisse di due sigma, sul supporto comune rispetto alle celle dell'intero ritaglio. La risposta fotometrica usa le differenze delle mediane con e senza iniezione, sul medesimo supporto, prima e dopo la sottrazione del fondo. Una misura richiede almeno quattro celle nell'apertura. La maschera di controllo nella stima affine usa la forma iniettata nota e lascia fuori le celle il cui centro ricade nell'ellisse di 2,5 sigma.

| Campo e profilo, 4 DN | Copertura del profilo campionato | Flusso conservato dal piano affine | Con maschera nota |
| --- | ---: | ---: | ---: |
| Orione, centro, 24 px | 100,0% | 98,70–98,72% | 99,89–99,90% |
| Orione, centro, 160 px | 100,0% | 91,30–91,31% | 99,53–99,54% |
| M20, centro, 24 px | 66,2% | 78,04–78,35% | 98,49–98,58% |
| M20, centro, 160 px | 49,4% | 18,53–18,67% | 94,64–95,32% |
| Orione, lato basso X, 160 px | 6,3% | 94,88–94,90% | 99,07–99,10% |

Gli intervalli coprono le quattro notti. Orione vicino al limite conserva quasi il 95% della risposta sulle celle misurabili, mentre quelle celle rappresentano solo il 6,3% del profilo campionato nel ritaglio. Nei casi da 24 e 64 px vicini al limite, entrambi i campi hanno meno di quattro celle e la fotometria viene dichiarata insufficiente. La maschera nota quantifica l'effetto di un controllo ideale; la sua costruzione da dati osservati, il rumore fisico, le morfologie indipendenti e il trasferimento nativo restano da verificare.

Riproduzione con Python 3.12. Passare a `inietta.py` la directory delle acquisizioni v3 e dei ritagli, la directory del precedente banco tra notti, la directory del runtime scientifico e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 9bedd12e3fd8643cac1ead73407ea719d40ab15169d2b3dd29884a9352320fe7. PixInsight è rimasto chiuso.
