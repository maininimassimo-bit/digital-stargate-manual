# BKL-046 — Omissioni incrociate nel confronto Gaia XP

Per FILTER_COLOR/4, il calcolo ha ricostruito il P90 del residuo cromatico
assoluto B−R sui dati dei due campi. Per ogni combinazione ha omesso una
stella usata per lo zero e una di verifica, mantenendo le stesse sorgenti
tra CFA diretto e debayer. Lo zero viene ristimato solo sulle stelle di
stima rimaste, in calibrazione A. I due modelli ottici e le calibrazioni
A e B restano distinti. Una seconda implementazione ha riletto il quantile.

| Campo | Esito con zero condiviso | Esito con zeri separati |
| --- | --- | --- |
| M8–M20 | Debayer favorito in 256/256 omissioni per ciascuna configurazione | Debayer favorito in 256/256 |
| IC 1805 | CFA diretto favorito in 96/96 per ciascuna configurazione | Debayer favorito in 12/96 con calibrazione A per ciascun modello. CFA diretto favorito in 96/96 con B. |

Le inversioni in IC 1805 presenti con zeri separati si vedevano già
escludendo una sola delle due stelle. La combinazione non ha prodotto
altre inversioni. Gli intervalli osservati con zero condiviso per
debayer meno CFA sono −0,03421 a −0,00241 mag in M8–M20 e +0,00025 a
+0,00213 mag in IC 1805.

L'esclusione dell'intero settore 14 aveva invece invertito la preferenza
in M8–M20 nel banco precedente. Le due perturbazioni misurano sensibilità
diverse. Le omissioni non aggiungono sorgenti indipendenti e non stimano
intervalli di confidenza. Nessuna chiusura scientifica o esecuzione nativa.

Due esecuzioni hanno prodotto lo stesso SHA-256 per il rapporto completo.
Il rapporto conserva gli esiti per singola omissione, con indici locali
alle coorti già definite. La copia compressa si ricostruisce byte per byte.
