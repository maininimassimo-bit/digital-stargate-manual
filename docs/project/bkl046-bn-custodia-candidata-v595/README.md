# BKL-046 · Riscontro candidato degli artefatti BackgroundNeutralization v595

Il verificatore associa il contesto della cattura a operazione, prenotazione, impronta della richiesta, matrice, codice di cattura e identità dei due processi. Ogni caso deve avere la stessa impronta del contesto e la stessa identità PixInsight, composta da PID e ora di creazione. Il file XISF associato viene verificato per impronta. La firma iniziale XISF serve come controllo di formato minimo. La verifica dei campioni salvati continua a dipendere dalla rilettura nativa prevista in v594.

Una serie completa di 24 casi viene passata al classificatore v593. Una cattura interrotta conserva solo il prefisso dei casi conclusi. Può includere l'immagine del caso immediatamente successivo, se l'interruzione è avvenuta prima della scrittura della relativa ricevuta. I risultati simulati rifiutano una ricevuta presa da un'altra esecuzione, un'immagine alterata, una prenotazione diversa, il riuso del PID con ora di creazione diversa e un caso mancante a metà sequenza.

Il verificatore controlla la coerenza strutturale dei dati forniti. Il launcher dovrà produrre il contesto e le ricevute a partire da evidenze R4 e Win32 autenticate. L'integrazione nel processo padre, la revisione indipendente e l'ammissione reale restano aperte. Il collaudo ha usato dati fittizi e non ha aperto PixInsight.
