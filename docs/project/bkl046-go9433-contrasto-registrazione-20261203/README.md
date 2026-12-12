# BKL-046 · GO-9433 · Sensibilità del contrasto alla registrazione

Il controllo riproduce le 63 misure della fotometria congiunta prima di introdurre spostamenti ai centri della sola posa lunga. Tiene fissi i pixel comuni con DQ zero, la correzione PAM e la posa corta. Per ogni chip e posa prova otto direzioni a metà e al valore del P90 di registrazione misurato sulle stelle riservate. Questi raggi forniscono una scala empirica per la prova di sensibilità.

Nelle 15 osservazioni con saturazione full well della primaria, lo spostamento coerente dei due centri al raggio P90 cambia il contrasto di un massimo per osservazione il cui P90 è **10,38 punti percentuali** sul supporto comune. L'escursione racchiude il contrasto della posa corta in 6 osservazioni su 15. Il P90 della stessa variazione è 5,39 punti nelle 48 osservazioni di confronto. Spostare solo il compagno dà 4,01 punti nel campione saturo, con 2 osservazioni su 15 che racchiudono il contrasto della posa corta.

Sulle sole ali, lo spostamento coerente porta il P90 della variazione massima a 55,46 punti nelle osservazioni sature e a 55,41 punti nei confronti misurabili. Tre delle 120 perturbazioni alla scala P90 non producono un fit positivo nel campione saturo con sole ali.

L'accordo possibile in una direzione esplorata descrive la sensibilità del fit. La prova non seleziona un nuovo centro, non attribuisce causalità allo spostamento e non trasforma il P90 di registrazione in un intervallo di confidenza. Nessuna esecuzione nativa o chiusura scientifica. [Fotometria congiunta delle coppie](../bkl046-go9433-flusso-componenti-20261203/README.md)

Riproduzione con verifica.py, radice H: dell'archivio coordinatore, directory della fotometria congiunta, dipendenze Python, motore ePSF fissato nel rapporto padre, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256.
