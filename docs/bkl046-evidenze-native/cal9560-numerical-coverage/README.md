# BKL-046 — Copertura e sensibilità dei risultati CAL-9560 in replica

I 32 scenari incrociano 4 stelle, 4 esposizioni lunghe e 2 assegnazioni incrociate delle stesse esposizioni corte a guida e riferimento. I 160 confronti comprendono cinque metodi per scenario e due rifiuti del raccordo a tre pixel per supporto DQ. L’unità osservativa non è il singolo confronto. Non si presume l’indipendenza fra scenari che condividono una stella o un’esposizione.

Sui 30 scenari comuni ai cinque metodi, la sostituzione rigida di nucleo e traccia porta i picchi in eccesso da 18 a 0 e l’RMS mediano del nucleo dall’11,95% allo 0,65% del picco di riferimento. L’errore fotometrico assoluto mediano in apertura passa dallo 0,25% allo 0,43%. Escludendo a turno ciascuna stella o ciascuna esposizione lunga, il verso di questi tre effetti resta concorde.

Il controllo rilegge la fixture v775 e lo ZIP v785 e verifica abbinamenti, esiti e scarti numerici entro la tolleranza di serializzazione. Per riprodurlo, eseguire coverage.py passando fixture.json e numerical.zip. I risultati riguardano il campione CAL‑9560 della replica. Rimangono da riprodurre nel runtime PixInsight e da valutare sugli altri campioni e assi scientifici.
