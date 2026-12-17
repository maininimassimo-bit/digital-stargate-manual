# BKL-046 — Registrazione a più ampia cattura della terza posa breve NGC288

La posa FLC j9l929dwq di 10 s era priva di una registrazione accettata nel controllo iniziale. Con la maschera originale, la ricerca di massimi SCI con vicinato 3×3 valido ha trovato tre candidati sul chip 2 e quattro sul chip 1. La correlazione non ha raggiunto la soglia di supporto.

Come prova astrometrica separata, il bit 4096 è stato ignorato soltanto nelle copie delle maschere usate per ricavare centri e stimare la trasformazione. La ricerca di traslazioni tra −512 e +512 pixel su ciascun asse ha individuato gli spostamenti X/Y approssimati a −168/−28 sul chip 2 e −166/−28 sul chip 1. La ricerca è stata ampliata dopo un tentativo entro ±128 pixel. I dodici bersagli fotometrici sono esclusi dalle ancore.

La scelta fra correzione affine e quadratica usa una suddivisione interna al campione di stima. Su un insieme di ancore distinto, il 90° percentile del residuo è 1,101 pixel sul chip 2 e 1,105 pixel sul chip 1. Entrambi superano la soglia preesistente di 0,75 pixel. La posa resta inadatta come riferimento per i dodici bersagli secondo il criterio applicato. I FITS e la maschera DQ che governa la qualificazione fotometrica conservano i byte originali. Nessun flusso misurato.
