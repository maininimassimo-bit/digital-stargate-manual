# BKL-046 — Recupero di segnali diffusi vicino ai bordi DECam

Su sei pose di M83 e NGC 1365, il test inietta un filamento e un profilo largo nei ritagli del CCD S12. Si confrontano il centro a 12 px dal bordo dell'array FITS e il centro a 48 px, nello stesso ritaglio da 96 px. Il criterio diagnostico congiunto richiede errore assoluto di flusso ed errore L2 di forma entro il 5%. Il fondo viene stimato prima e dopo l'iniezione, sullo stesso supporto.

| Profilo largo, due campi | A 12 px dal bordo | A 48 px dal bordo |
| --- | ---: | ---: |
| Maschera DQ, offset costante, casi entro soglia | 0/36 | 0/36 |
| Maschera DQ, piano affine, casi entro soglia | 0/36 | 0/36 |
| Maschera con verità d'iniezione, offset costante | 36/36 entro soglia | 36/36 con supporto insufficiente |
| Maschera con verità d'iniezione, piano affine | 36/36 entro soglia | 36/36 con supporto insufficiente |

Con la sola maschera DQ, la mediana del flusso largo recuperato a 12 px è 56–66% con offset e 14–15% con piano. La maschera che conosce l'iniezione esclude il segnale dai campioni di fondo e può lasciare troppo poco supporto per il fit. È un controllo diagnostico. Al bordo sono misurati solo i pixel validi ancora presenti nell'array. Le pose e i ritagli riusano regioni correlate.

Sono conservati esiti e astensioni di tutte le 576 valutazioni. La replica è identica byte per byte. Il test aggiunge evidenze parziali sul fondo diffuso e sui bordi. Restano aperti il recupero su segnale diffuso reale con riferimento indipendente e la replica nativa.
