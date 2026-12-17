# BKL-046 — Covarianze Gaia XP per le coorti cromatiche

Il TAP DR3 di ARI ha restituito le 61 sorgenti già fissate per due campi,
22 per IC 1805 e 39 per M8–M20. Due risposte con proiezioni di colonne
diverse coincidono per tutti i coefficienti, gli errori e le correlazioni
comuni. Entrambe le bande hanno 55 coefficienti per sorgente. Le matrici
di correlazione dei coefficienti hanno autovalore minimo positivo.

La calibrazione GaiaXPy locale ha proiettato tutte le sorgenti sui 41 campioni
della griglia precedente. Rispetto agli spettri campionati archiviati, lo
scarto relativo L2 delle curve di flusso ha mediana 0,206% e massimo 0,597%.
Per i vettori degli errori marginali gli scarti sono 21,81% e 43,42%. Le
covarianze appena proiettate costituiscono quindi un riferimento formale
distinto. Lo scarto tra le incertezze va riconciliato prima di usare le
matrici come sostituto del riferimento campionato.

I dati originali e le matrici sono conservati su H: e K:. Il pacchetto GitHub
contiene codice, impronte e riscontri aggregati. Nessun dato di sorgente
originale viene incluso. PixInsight è rimasto chiuso.
