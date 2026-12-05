# BKL-051 F06 · Curva fotonica con acquisizioni appaiate

La funzione riceve coppie di immagini intere gia ammesse dal controllo d'ingresso. A ogni livello misura media e semivarianza temporale della differenza. Sottrae media e semivarianza del dark a stessa durata. Riporta anche le frazioni ai limiti del convertitore e la differenza di media fra pose della stessa coppia, conservando tutti i pixel. Il chiamante seleziona prima della misura i livelli del fit.

La linearita si misura sul segnale netto rispetto al tempo di posa, a illuminazione fissata. La pendenza di varianza netta rispetto al segnale fornisce il guadagno in ADU/elettrone. Il rumore a esposizione zero e estrapolato dal fit della varianza dei dark e comprende la quantizzazione. Il rapporto conserva i risultati delle due sessioni e la differenza simmetrica fra le stime del guadagno.

Nella replica il guadagno impostato a 1,600 ADU/elettrone e stato recuperato come 1,598 e 1,599 su due semi indipendenti. La simulazione non lineare ha prodotto uno scarto massimo del 3,23% sulla dinamica del fit, pur continuando a dare una pendenza fotonica vicina al valore impostato. Il caso mostra la necessita di verificare separatamente il fit di linearita. Sono state collaudate anche la contabilizzazione dei campioni ai limiti, una durata duplicata e due errori di configurazione del fit.

I parametri sintetici collaudano il calcolo. Per qualificare la camera servono serie originali controllate, verifica della stabilita della sorgente, incertezza empirica e ripetibilita. Nessun pixel della 695A-M e stato usato in questa replica. Nessun avvio PixInsight o richiesta di ammissione.
