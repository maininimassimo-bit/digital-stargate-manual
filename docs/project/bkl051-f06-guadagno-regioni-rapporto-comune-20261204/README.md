# BKL-051 F06 · Controllo regionale con lo stesso rapporto di illuminazione

Il controllo usa il frame completo e le nove regioni di 256 × 256 pixel del protocollo M51 fissato. Confronta il guadagno di ogni regione con quello dell’intero rivelatore usando la stessa coppia flat/dark e lo stesso rapporto q di illuminazione. Il rapporto del monitor è comune alla regione e al riferimento. Il calcolo conserva questa dipendenza e valuta lo scarto simmetrico per tutti i q ammessi.

I limiti dello scarto si ottengono dal rapporto fra polinomi di grado quattro, rappresentati nella base di Bernstein su sottointervalli. Il calcolo usa aritmetica razionale e registra se tutta la banda cade entro il limite, se ne resta fuori oppure se la decisione dipende dal rapporto di illuminazione. Le regioni contribuiscono anche al frame completo. Il confronto misura omogeneità spaziale relativa entro la coppia e non fornisce intervalli di confidenza empirici.

Il banco sintetico usa frame a dimensione piena. Nel caso uniforme tutte le nove regioni rientrano nella soglia del banco. Con un guadagno locale simulato di 1,83 ADU/elettrone e 1,60 altrove, la sola regione centrale supera la soglia per tutti i rapporti ammessi. Lo scarto rispetto al frame completo resta fra 14,079% e 14,126%. La soglia del 4% è un parametro di collaudo. Sono state verificate 10.874 condizioni numeriche e logiche. Due repliche hanno prodotto lo stesso rapporto.

Per il banco usare collauda.py con la cartella NumPy e un nuovo output JSON. La replica usa il protocollo M51 e il modulo del guadagno nelle directory adiacenti su K, entrambi fissati per hash. La qualifica sul sensore richiede coppie originali controllate, limiti stabiliti prima dell’analisi e ripetizioni indipendenti. Nessuna prova PixInsight è stata eseguita.

[Ingresso XISF e monitor](../bkl051-f06-guadagno-ingresso-xisf-20261204/README.md)
