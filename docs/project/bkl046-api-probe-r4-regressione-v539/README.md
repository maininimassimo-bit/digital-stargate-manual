# Verifica di regressione del rilievo ARB-APIOP-R4-001

L'impronta del modulo corretto coincide con quella fissata dai due descrittori API probe già eseguiti. La regressione esercita le classi con processi simulati. Per entrambi i ruoli, custode e padre, copre l'handle assente, il canale mancante e la lettura del PID che fallisce.

In tutti e sei i casi il riferimento all'oggetto originale e il primo errore restano disponibili. Gli eventi di errore e chiusura successivi sono registrati, e la custodia fallita impedisce di proseguire. Un controllo distinto conferma il rifiuto dopo l'uscita inattesa del custode. Due esecuzioni hanno prodotto lo stesso JSON.

Il collaudo non ha avviato processi reali, consultato il registro condiviso o richiesto l'ammissione. Copre la regressione con i byte dei due descrittori storici. Non approva nuovi launcher e non aggiunge una prova nativa o una chiusura scientifica.
