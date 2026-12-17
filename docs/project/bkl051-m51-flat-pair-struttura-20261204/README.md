# BKL-051 — Struttura spaziale dei residui dei flat M51

Il controllo riproduce le cinque differenze L-Pro e la correzione di scala sui blocchi disgiunti del riscontro precedente. Decompone la varianza residua in medie di riga, medie di colonna e resto. Confronta il resto con una permutazione deterministica che conserva la distribuzione dei valori e ne altera la posizione. Le medie 64 × 64 sono confrontate su una griglia fissa di 32 × 42 blocchi.

- Le medie di riga e colonna insieme spiegano meno dello 0,085% della varianza residua.
- Dopo aver rimosso le medie, la correlazione tra pixel orizzontalmente adiacenti è fra 0,00290 e 0,00403 in tutte le coppie. La correlazione verticale è fra −0,00058 e −0,00003. Nel controllo permutato, in entrambe le direzioni i valori restano tra −0,00077 e +0,00061.
- Nei blocchi 2 × 2, il rapporto tra varianza della somma e somma delle varianze va da 1,0008 a 1,0045, contro 0,9986–1,0003 nel controllo. Le dieci correlazioni tra immagini residue di coppie diverse sono comprese fra −0,00071 e +0,00042 a livello di singolo pixel. Fra i blocchi da 64 pixel per lato variano da −0,062 a +0,068.

Il risultato distingue una piccola correlazione orizzontale entro ciascuna coppia dalla scarsa correlazione osservata fra coppie. Non attribuisce la struttura al sensore o alla pipeline e non dimostra l'indipendenza scientifica né il rumore di lettura. Le due repliche archiviate su K: sono identiche. SHA-256 `e75f366c416610a9fab972c8a4b30ea24295a3989e9c16a93ce7c3b8e951255d`. Nessun avvio PixInsight o chiusura scientifica.
