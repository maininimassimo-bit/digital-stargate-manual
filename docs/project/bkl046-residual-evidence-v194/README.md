# BKL-046 · Continuità R4 dopo l'uscita dell'helper Drizzle

Il supervisore apre gli handle dei cinque processi prima della consegna. Per la fase terminale verifica dallo stesso handle che l'helper sia uscito a zero, poi ricontrolla i quattro processi superstiti e le copie dei record R4. Soltanto la stessa generazione può essere restituita al controllo prima della chiusura della finestra. Il verificatore non richiede una nuova apertura dell'helper per PID.

Due serie identiche con il coordinatore installato e un registro isolato hanno verificato l'uscita a zero e il rilascio successivo all'uscita del padre. Nei tre casi avversi il coordinatore ha trattenuto la riserva. I casi erano helper ancora attivo, uscita a 37 e modifica del record originale dopo l'uscita. Le prove usano processi testimone. Restano l'innesto del verificatore nel launcher PJSR e la revisione indipendente prima dell'ammissione.
