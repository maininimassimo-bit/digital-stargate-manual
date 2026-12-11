# Registrazione a campo ampio delle pose da cinque secondi

Per ciascuna regione A8 usare nove ritagli disgiunti da 256 pixel, con centri su una griglia di passo 300 pixel. Riproiettare ciascuna posa candidata sul WCS di A8 con interpolazione bilineare. Escludere pixel DQ non zero, bordi e valori non finiti. Richiedere copertura comune di almeno l'80% per ogni ritaglio.

Applicare la stessa compressione asinh, la sottrazione della componente a scala di quattro pixel e l'apodizzazione. Stimare la traslazione con correlazione nel quadrato di raggio 96 pixel. Richiedere un coefficiente normalizzato almeno 0,15 e un picco almeno il 20% sopra ogni massimo a distanza maggiore di quattro pixel. Rifinire il massimo mediante interpolazione parabolica sui due assi.

Usare i cinque ritagli a scacchiera con somma degli indici pari per stimare la mediana. Richiedere almeno tre ritagli di stima e due indipendenti di controllo. Il P90 della distanza fra i controlli e la mediana deve essere al più un pixel A8. Conservare tutti i rifiuti. Solo dove il controllo riesce, proiettare il centro A8 nella posa candidata con la correzione stimata e riportare i flag DQ del nucleo. Il collaudo geometrico non sostituisce la fotometria.
