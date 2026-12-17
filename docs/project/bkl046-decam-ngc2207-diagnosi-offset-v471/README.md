# BKL-046 — Diagnosi degli offset fotometrici su NGC2207

La rianalisi riapre gli otto file FITS archiviati in v457 e riproduce esattamente gli RMS precedenti per due notti, quattro CCD e cinque tracciati DR4. Due esecuzioni con le dipendenze disponibili in due directory distinte hanno prodotto lo stesso JSON.

Per ogni CCD escluso, sono stati esaminati solo gli altri tre CCD per scegliere tra dati grezzi, correzione della sola r, sola g ed entrambe. Il criterio ha usato l'errore quadratico medio delle tre metriche rispetto al riferimento SkyMapper trasferito, con una seconda suddivisione tra CCD donatori. Le misure DELVE del CCD escluso sono intervenute soltanto nella valutazione finale.

Il selettore ha scelto la correzione a due bande in tutti i 40 confronti. Sul riferimento DELVE ha migliorato tutte le tre metriche in 3/8 casi con il tracciato centrale e in 3/8–5/8 secondo il tracciato. La correzione di entrambe le bande può quindi essere selezionata dal confronto interno senza migliorare tutte le metriche esterne. Per la notte del 3 maggio, il bias grezzo di g rispetto a DELVE era positivo in tutti i CCD e superava la dispersione, con valori arrotondati 0,10–0,12 mag contro 0,01–0,04 mag. Il 20 dicembre aveva bias g fra circa −0,02 e −0,01 mag. La scomposizione di tutti gli RMS ha verificato che gli offset costanti modificano il bias e lasciano invariata la dispersione di ciascuna coorte esclusa.

Sono le stesse esposizioni del confronto v457. La diagnosi è esplorativa, senza qualificazione automatica né chiusura scientifica. Per una verifica prospettica successiva occorrono una coorte e pose indipendenti e un criterio congelato prima delle misure.
