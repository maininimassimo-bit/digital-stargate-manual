# BKL-046 — Scomposizione del residuo cromatico nelle due metà

Si ricostruiscono gli stessi flussi delle due metà interlacciate di IC1805 e M8–M20. I controlli ripetono esattamente i P90 precedenti, sia rispetto a Gaia XP sia nella differenza temporale. Per ciascuna stella, l'errore quadratico medio delle metà è la somma del quadrato del residuo medio e del quadrato della semidifferenza. Quest'ultimo termine è indipendente dal riferimento stellare e dallo zero applicato a entrambe le metà.

Le cifre sotto sono differenze debayer meno CFA, in milionesimi di mag². Gli intervalli riassumono le due calibrazioni. I valori negativi favoriscono il debayer per quella misura.

| Campo e risposta adottata | Differenza del termine temporale | Differenza MSE con zero condiviso | Differenza MSE con zeri separati |
| --- | ---: | ---: | ---: |
| IC1805, due curve Canon | da −242 a −231 | da −31 a −24 | da +24 a +56 |
| M8–M20, Sony | da +58 a +68 | da +174 a +274 | da +211 a +313 |
| M8–M20, Siril | da +58 a +68 | da −669 a −600 | da −590 a −511 |

In IC1805 la dispersione fra stelle del residuo medio cresce con il debayer e compensa gran parte della riduzione del termine temporale. Il verso del totale cambia con la politica di stima dello zero. In M8–M20 la dispersione del residuo medio diminuisce con il debayer per entrambe le risposte. Il quadrato del residuo medio globale aumenta e il bilancio complessivo cambia con la risposta spettrale adottata. I risultati includono tutte le rimozioni di singole stelle senza ricalibrare lo zero.

Il residuo medio può includere errori del riferimento, dello zero o altri effetti condivisi fra le metà. Una separazione temporale per campo non identifica la loro origine. Il rapporto documenta la dipendenza dalla scelta della metrica e mantiene aperta la validazione con risposta effettiva misurata e prove native.