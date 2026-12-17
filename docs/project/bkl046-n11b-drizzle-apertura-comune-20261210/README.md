# BKL-046 N11B · fotometria con lacune sulla stessa apertura valida

Il controllo ha riprodotto il rapporto precedente e ricalcolato le
384 configurazioni di drizzle. L'intersezione con il supporto DQ originale
conserva tutti i pixel validi del coadd con lacune in questa prova.

Su 64 confronti completi per modalità di peso, ridurre il supporto sul
coadd originale da solo non cambia il segno del contrasto fra visite.
Cambiare invece i contributi che entrano nel coadd, mantenendo identica
l'apertura misurata, riproduce le 7 inversioni con pesi uguali e le 4
con pesi ERR. La variazione di contrasto a supporto fisso va da −4,53
a +1,91 punti percentuali con pesi uguali e da −4,01 a +1,77 con
pesi ERR.

Le due esecuzioni rileggono lo stesso insieme di pose osservate da H:.
Sono una verifica di ripetibilità del calcolo sulle tre sorgenti ACS
nelle due bande. Le lacune sono simulate e i dati sono monocromatici.
L'asse CFA_DITHER_DRIZZLE/3 resta aperto. Nessuna esecuzione PixInsight.

Per riprodurre, conservare come directory sorella il controllo precedente
`BKL046-N11B-Drizzle-Pesi-Lacune-20261210` con `misura.py`, il protocollo
e `riscontro.json`. Eseguire `prova.py` con la radice dei controlli
predecessori, il runtime NumPy/Astropy (presente anche sul percorso di
importazione Python), il runtime drizzle, la radice degli archivi ACS
e un percorso JSON di uscita ancora libero.
