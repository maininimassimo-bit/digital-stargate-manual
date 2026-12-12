# BKL-046 — Rapporti originali SPCC, Gaia e riferimenti spettrali

Il lotto consegna 50 rapporti originali della capsula v1.146. Il riscontro documenta gli ordinali, i byte, gli SHA-256 e i blob Git. Sono conservate le verifiche di riproduzione, la storia delle correzioni e gli esiti negativi. L'originale 639 resta in revisione.

- Nella prova SPCC gaussiana archiviata sono rigenerati 50.331.648 campioni. Gli esiti registrati includono otto ritorni positivi, otto negativi e 59 associazioni CSV mancate. I rapporti MAD zero e positivo conservano le differenze fra calcolo, applicazione e ipotesi numerica di riscalamento.
- Nel controllo negativo narrowband l'immagine a banda larga con parametri narrowband lascia il predittore di catalogo degenere. Le quadrature e la LSF artificiale restano controlli offline. I preflight NGSL/Gaia conservano l'associazione candidata e il requisito di un riferimento indipendente.
- Per la covarianza formale GaiaXPy su 343 campioni, il rango numerico osservato è 92 sopra la soglia fissata. Nel ramo di esportazione isolato sono conservati due certificati a forma quadratica negativa, per il caso artificiale e per il candidato. La propagazione astrofisica e l'esecuzione dell'intero software richiedono evidenze proprie.

Per estrarre gli originali, passare a estrai.py la capsula, l'inventario v590 e una directory locale esistente e vuota. Nessuna prova nativa o chiusura scientifica è attribuita a questo lotto.