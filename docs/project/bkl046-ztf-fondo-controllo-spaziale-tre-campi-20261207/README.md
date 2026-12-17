# BKL-046 · Sensibilità spaziale del fondo in Orione, M20 e Cigno

Si ripete il controllo in cui il filamento sintetico entra solo nelle tre notti usate per costruire la maschera. La notte valutata rimane identica. Nei 112 casi misurabili originali si omette un quadrante alla volta, definito dalle mediane delle coordinate del supporto. Maschera e piano si ricalcolano sulle celle di addestramento rimaste. L'apertura della misura e il suo segnale controfattuale di riferimento rimangono fissi. Tutte le 448 omissioni sono misurabili.

Per i filamenti larghi e deboli di M20 il controllo con tutto il campo dava zero, ma nell'apertura a basso X il deficit arriva al 21,0% del benchmark dopo omissione. Considerando tutti i casi, gli intervalli attraversano zero in 11 casi M20, 10 Orione e 6 Cigno. Le ampiezze massime osservate dopo omissione sono 21,0%, 9,13% e 13,84% rispettivamente. Il rapporto conserva l'ampiezza, il segno e il numero di celle dell'apertura nel quadrante omesso.

Il risultato misura la sensibilità alla distribuzione delle celle del fondo. Non è un intervallo di confidenza o una stima della frequenza nel cielo reale. Il Cigno rimane un campo di verifica distinto dai due campi di sviluppo. Il confronto non costituisce una prova PixInsight.

Riproduzione con `python -I -S -B verifica.py <radice-fonti> <rapporto>`. Il riscontro di partenza viene riprodotto esattamente. Le due repliche producono SHA-256 997a1e956f59128041bcd9124cdac9750c32f94ac4f0c9ba13f3255c730ac375.