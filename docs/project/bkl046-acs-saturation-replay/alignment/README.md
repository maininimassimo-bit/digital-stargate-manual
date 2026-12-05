# BKL-046. Ricomposizione ACS17656 con calibrazione e registrazione incrociate

Due pose sature da 150 s sono confrontate con due pose brevi da 40 s. A turno una posa breve fornisce la guida e l'altra il nucleo di verifica. Per ciascuna posa lunga allineiamo le guide usando solo le ali. Riapplichiamo entrambi gli allineamenti, stimati su FLT e su FLC, ad ambedue i prodotti. Il confronto include la centratura intera. Tutti i metodi usano gli stessi pixel ammessi per quella posa lunga, un fondo comune per geometria e la stessa normalizzazione temporale.

| Raccordo da 3 pixel | Scarto di flusso su prodotti e scambi |
|---|---:|
| Centri interi | da −9,34% a −6,24% |
| Con registrazione subpixel stimata su FLT | da +0,04% a +0,42% |
| Con registrazione subpixel stimata su FLC | da +0,84% a +1,83% |

Il report conserva anche i valori senza sostituzione, quelli con raccordo netto o da 2 pixel e il gradiente al bordo della scia. Il risultato cambia quando si cambia la geometria a prodotto fissato. I centri subpixel ottenuti nei due prodotti differiscono fino a 0,625 pixel lungo Y nelle coppie esaminate. La prova non separa il fenomeno fisico della CTE da altre differenze nei prodotti e dall'interazione con il modello di registrazione.

Il supporto incrociato conserva solo 294/317 pixel nella posa primaria e 296/317 nella replica. Entrambe restano sotto il 97% fissato. Gli scarti radiometrici subpixel sono quindi diagnostici e nessuna configurazione è qualificata per il recupero. Le pose e le guide appartengono a una sola sorgente e le due correzioni provengono dalle stesse esposizioni. Nessun avvio PixInsight.

Riproduzione su DSG-Shared con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a misura.py le dipendenze, BKL046-ACS17656-01-scorta-gain2-v1, BKL046-ACS17656-CTE-nucleo-v1, BKL046-ACS17656-registrazione-ricomposizione-v1, BKL046-ACS17656-ricomposizione-reale-v1, BKL046-ACS17656-supporto-comune-v1, il protocollo e un nuovo percorso di rapporto. Le due esecuzioni hanno prodotto rapporti byte-identici.
