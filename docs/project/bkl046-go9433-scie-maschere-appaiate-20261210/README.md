# BKL-046 — Saturazione nelle pose brevi e lunghe GO9433

Tutte e quattro le scie delle pose da 340 secondi si sovrappongono a pixel già marcati saturi nelle pose da 10 secondi. Il confronto trova da 5 a 7 pixel coincidenti per scia, oppure da 20 a 23 usando l'intorno da 3×3. Tutte le coincidenze dirette hanno DQ 4352, cioè i bit 256 e 4096. Le due fasce spostate di 20 pixel non hanno nessuna coincidenza con il bit 256. Il picco fuori catalogo del caso 1152 cade su un pixel della proiezione.

Le esecuzioni dai FITS su H e K coincidono byte per byte. Il rendiconto v470 registra la coincidenza geometrica delle aree sature e mantiene aperta la validazione del flusso recuperabile, insieme agli altri assi scientifici.
