# BKL-051 F06 · Controllo degli intervalli di posa della proposta a 288 slot

Il verificatore lega ogni intervallo di posa al CSV di revisione, al file originale dichiarato e alla sua impronta. Distingue l'ordine fisico nei due gruppi da 144 dal numero di blocco canonico dei 240 slot precedenti. Gli slot aggiunti hanno numero canonico nullo. Il calcolo degli intervalli riusa il verificatore temporale congelato per SHA-256, comprese l'intersezione dei vincoli delle ancore, l'ordine degli eventi host e la verifica dell'intero intervallo.

Il banco sintetico ha percorso 288 slot e 48 pause fra il fotogramma precedente e il primo target. I report di due esecuzioni coincidono. Ai dodici rifiuti storici si aggiungono cinque casi, fra cui uso del numero canonico nel supplemento e uso dell'ordine precedente nelle pose di riconnessione.

Interfaccia: Python 3.12 con verifica.py, verificatore temporale precedente, CSV fissato, JSON telemetria, JSON evidenze, percorso di uscita nuovo e i due limiti esterni --tolerance-us e --rate-error-ppm. Il rapporto verifica la coerenza dei dati dichiarati. Rilettura degli XISF, autentica del monitor, durate e bande di pausa fisiche e revisione del piano restano requisiti distinti. Nessun aggiornamento del piano congelato, acquisizione reale o ammissione.
