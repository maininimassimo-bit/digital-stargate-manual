# ZTF · Ripetibilità del contrasto osservato dopo la stima del fondo

Il calcolo usa le immagini originali senza sorgenti iniettate e lo stesso supporto DQ comune. L'apertura definisce un contrasto medio residuo su celle di 64 pixel. La scala di ogni notte è portata allo zero fotometrico della prima notte mediante MAGZP. Si conserva anche il riscontro in DN originali. La prova controlla che nessuna notte possa influenzare la propria maschera.

| Campo | Aperture valutate / escluse | Segno stabile, senza maschera / due notti / tre notti | Aperture con minore disaccordo tra notti rispetto al fit senza maschera, due / tre notti |
| --- | ---: | ---: | ---: |
| Orione | 4 / 2 | 3 / 4 / 4 | 4 / 4 |
| M20 | 4 / 2 | 4 / 4 / 4 | 0 / 0 |
| Cigno | 6 / 0 | 6 / 6 / 6 | 2 / 1 |

A M20 i contrasti sono identici fra le tre regole. Nel Cigno, l'unanimità aumenta il disaccordo in cinque aperture su sei dopo la normalizzazione. Senza la normalizzazione MAGZP, il disaccordo diminuisce in tre aperture su quattro in Orione con entrambe le regole, e nel Cigno in tre con l'accordo a due e in zero con l'unanimità. Il confronto dipende dalla scala fotometrica. La stabilità del segno e la ripetibilità riguardano il contrasto nei dati osservati, che contiene anche fondo e sorgenti. Restano da verificare la calibrazione assoluta del segnale diffuso e la prova PixInsight nativa.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre passare nell'ordine le cartelle delle acquisizioni originali, del banco fondo-guadagno, del runtime numerico, delle iniezioni pixel, delle maschere, del Cigno, del controllo donatrici, del confronto di unanimità, del trasferimento morfologico e la directory di lavoro.
