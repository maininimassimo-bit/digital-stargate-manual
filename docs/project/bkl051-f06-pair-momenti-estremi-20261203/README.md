# BKL-051 F06 · Stabilità numerica delle statistiche di coppia UInt16

Il controllo usa le esatte funzioni archiviate del calcolo di coppia e della ricorrenza di Welford. Otto coppie sintetiche da 2752 × 2160 pixel mettono alla prova l'ordine dei campioni, le differenze costanti e le escursioni di un ADU o dell'intero intervallo. Il confronto verifica i tre assi sul frame e sulla riga finale. L'oracolo Python fissato ricalcola la varianza dai totali interi e applica il limite di ingegneria vigente.

La sorgente storica supera 44 confronti su 48. Quattro varianze sul frame completo eccedono il limite, con un massimo di 14,24 volte la tolleranza quando un valore estremo all'inizio è seguito da quasi sei milioni di valori alti. Il risultato spiega come l'oracolo possa respingere un'uscita su questi ingressi sintetici.

La candidata ricava le medie centrate dei prefissi dai totali interi e conserva l'accumulo compensato degli incrementi di Welford. Supera 48 confronti su 48, senza cambiare la tolleranza. L'errore massimo è inferiore allo 0,56% del limite secondo l'oracolo Python. Il candidato validatore riconosce il nuovo identificatore aritmetico. In un controllo separato l'adattatore ha costruito un evento su 5.944.320 campioni per ingresso e dieci regioni. Il nuovo validatore lo accetta e respinge il vecchio identificatore. Il validatore storico respinge il nuovo.

Il candidato e i rapporti sono archiviati sul K: fisico. La prova impiega sorgenti PJSR eseguite in Node su array sintetici. Restano da congelare il pacchetto completo, verificare gli altri vincoli del launcher e sottoporre il nuovo soggetto a revisione. Nessun avvio PixInsight, nessuna ammissione R4 e nessuna chiusura scientifica.
