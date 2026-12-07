# BKL-046 · Sessione completa del client PJSR in replica

Il collaudo esegue il client JavaScript, l'ingresso fotometrico e la consegna dei risultati su 14 visite nella stessa sessione. Un ponte di prova inoltra i messaggi a una pipe Windows con il server del supervisore. Gli ingressi sono FITS realmente custoditi e verificati per SHA-256 prima di creare le finestre testimone. I pixel delle finestre testimone provengono dai timbri di riferimento già estratti. Il calcolo riproduce 1.232 magnitudini, chiude le 28 finestre e completa 121 scambi confermati.

Nel caso alterato il ponte modifica un blocco e ricalcola l'impronta di trasporto, mantenendo la ricevuta originale del risultato. Il server respinge il digest finale e rimuove i file in custodia. Due prove hanno prodotto rapporti byte per byte identici.

Eseguire python -I -S -B collauda.py <radice-fonti> <node-assoluto> <nuovo-rapporto> <geometria> <timbri> <intestazioni> <impronte> <riferimento>. Gli ultimi cinque ingressi sono gli stessi della prova Client-PJSR. L'archivio H/K include anche i moduli dipendenti.

La sessione usa finestre testimone e una prenotazione di prova. Restano da verificare la connessione effettiva del processo PixInsight, i valori restituiti dall'importazione FITS e l'ammissione R4 canonica.