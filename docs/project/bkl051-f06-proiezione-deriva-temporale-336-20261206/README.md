# Sensibilità dei contrasti F06 a 336 pose alla deriva temporale

Si applicano i pesi esatti del piano congelato alle risposte artificiali di una componente spaziale. I tempi del test riproducono il banco sintetico già archiviato. Si confrontano l'ordine dei blocchi, il tempo trascorso alla prima risposta e il tempo trascorso nelle singole immagini prima di calcolare la differenza fra prima immagine e mediana delle quattro successive. Le fasi di riconnessione restano fuori dai contrasti connessi.

| Segnale unitario inserito | Massimo valore assoluto propagato al contrasto |
| --- | ---: |
| Costante, lineare o quadratico nell'ordine dei blocchi | 0 esatto |
| Lineare nel tempo trascorso alla prima risposta | 0,02781 |
| Quadratico nel tempo trascorso alla prima risposta | 0,02967 |
| Lineare per posa, prima della differenza con la mediana | 0 esatto |
| Quadratico per posa, prima della differenza con la mediana | 0,00840 |

Il tempo è normalizzato sull'intera sequenza connessa di ciascuna sessione. I valori sono i massimi sulle due sessioni e sui due modelli, con e senza indicatore del primo blocco. I risultati riguardano il calendario sintetico e i modelli senza esclusioni. Prima di attribuire un effetto alla camera o alla luce serve verificare i tempi osservati e la deriva spaziale sulle acquisizioni controllate.

Per riprodurre passare a proietta-deriva.py la radice dei dossier F06 e un nuovo percorso di uscita. Le due esecuzioni hanno prodotto lo stesso SHA-256 0749da2c8b34823daa861be4ac3fbef9b0237ff9c395084a049350057f261d8e.
