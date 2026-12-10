# Confronto della fotometria A8 prima e dopo la correzione CTE

Usare i prodotti FLT e FLC della stessa esposizione A8. Verificare identità, durate, chip, guadagno, coordinate WCS ai centri e riferimenti di calibrazione. Registrare tutte le differenze rilevanti delle intestazioni. Il confronto misura l'effetto congiunto delle differenze di calibrazione se i due prodotti non differiscono per la sola CTE.

Riprodurre dai FITS la misura FLT v472. Ripetere sul FLC con le stesse regioni, gli stessi requisiti DQ, lo stesso fondo e la stessa PAM. Confrontare le aperture che ricadono sullo stesso picco. Per le aperture ammesse in entrambi i prodotti riportare il rapporto FLC/FLT e il nuovo rapporto rispetto al riferimento Gaia, usando PHOTFLAM FLC. Gli errori formalmente propagati della stessa esposizione non sono indipendenti.

La verifica riguarda la fotometria insatura A8. Non trasferire i risultati alle scie delle pose da 340 secondi.
