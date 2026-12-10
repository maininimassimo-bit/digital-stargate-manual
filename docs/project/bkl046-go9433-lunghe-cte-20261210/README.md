# BKL-046 — Correzione CTE delle pose GO9433 da 340 secondi

Le due coppie FLT e FLC differiscono nello stato CTE fra le intestazioni confrontate. Lo spostamento WCS ai centri è minore di 0,000001 pixel. Le maschere FLT rimangono fisse e i conteggi sono riprodotti dai due archivi fisici.

La correzione cambia la somma dell'unione di apertura e scia di meno dello 0,003%, tanto con il fondo mediano quanto con il fondo interpolato. Nell'alone trasversale da tre pixel il cambiamento assoluto massimo è lo 0,069%. Nessun DQ cambia nell'unione. Nell'alone cambia il DQ di un pixel per 284 e tre pixel per 1152.

Questi risultati delimitano l'effetto del passaggio FLT/FLC sulle maschere fissate. L'incertezza sulla carica attribuibile alla sorgente e sulla linearità fra le esposizioni resta aperta.
