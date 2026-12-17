# BKL-046 MARS DECam · prova dell'osservatore nel ciclo R4

Il firmatario legge i riscontri terminali e richiede una prova firmata per la finestra originale. L'osservatore rilegge gli stessi riscontri, verifica HWND, PID, FILETIME, sessione e immagine con Win32 e firma la risposta. Il firmatario verifica una nuova sfida a ogni rilettura, anche prima e dopo la firma del mandato di chiusura.

Nel primo collaudo le riletture preliminari hanno fatto scadere il mandato prima del consumo. La revisione calcola la finestra di validità al momento della firma, dopo le riletture preliminari e con il limite dell'autorizzazione superiore. I 20 secondi per l'avvio e i 15 secondi per la chiusura restano invariati.

Il collaudo su DSG-Shared usa il coordinatore R4 in replica, il padre originale, una finestra Qt e firme Ed25519 con chiavi di prova distinte per osservatore e firmatario. Il produttore scientifico è simulato. Il rapporto distingue il ciclo valido dal riuso della prima risposta a una seconda sfida, prima della firma del mandato di chiusura.

Lo scambio della prova firmata nel collaudo è locale al processo Node, con un processo Win32 separato per la verifica grafica. Rimangono da qualificare la consegna tra i due token Windows, la chiave dell'osservatore attestata nel fascicolo, le revisioni ARB e RQ e l'ammissione reale. PixInsight è rimasto chiuso.
