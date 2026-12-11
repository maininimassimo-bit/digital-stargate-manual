# BKL-046 MARS/ZTF — pipe Windows per la custodia XSPD

La replica usa la named pipe locale del candidato, con client remoti respinti, limite di 4 KiB e I/O delimitato. Per ogni richiesta il supervisore confronta il PID restituito da Windows con l'handle del testimone originale e ricontrolla tempo di creazione e sessione. L'uscita è verificata sullo stesso handle prima di liberare i file.

La replica nominale accetta quattro esportazioni. Restano respinte una modifica della QE e un file alterato prima della custodia. Un altro processo locale che si connette allo stesso endpoint viene respinto prima di ricevere una risposta. Due assemblaggi e due collaudi producono gli stessi byte. La pipe è reale e il banco usa il framing delle risposte previsto dal client PJSR.

FilterManager è simulato e il client è Node. Restano da verificare la lettura e scrittura della pipe con PJSR, il processo PixInsight effettivo, la qualifica SCM e l'ammissione R4. Nessuna esecuzione PixInsight o chiusura scientifica.
