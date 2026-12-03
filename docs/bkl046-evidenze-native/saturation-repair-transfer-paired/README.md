# BKL-046 — Trasferibilità della riparazione CAL-9560 e GO-9433

Per ogni confronto valido si sottrae la metrica dello stesso caso senza riparazione. La sintesi riporta la mediana delle differenze per stella, quindi la mediana tra stelle. I due programmi vengono riportati separatamente. Le stelle e le assegnazioni di esposizioni correlate non sono trattate come repliche indipendenti.

La riparazione rigida riduce l’RMS del nucleo in CAL-9560 per 4 su 4 stelle. Nel trasferimento tra visite GO-9433 lo peggiora per 42 su 58 stelle ammissibili. Il segno mediano del peggioramento resta lo stesso in entrambe le direzioni fra visite. Su GO-9433, limitando il confronto ai 57 casi comuni ai tre interpolatori, Lanczos-3 riduce l’RMS del nucleo per 28 su 45 stelle, con più errore fotometrico in apertura per 28 su 45 stelle e più RMS al bordo per 44 su 45.

L’esito copre un controllo di trasferibilità di SATURATION_BLEND/4. I campioni hanno condizioni diverse. Il test non isola causalmente il contributo di visita, registrazione, campionamento o filtro e non determina una regola generale di sostituzione. La prova in PixInsight e i controlli estesi restano aperti.

Riproduzione. Eseguire paired-compare.py passando nell’ordine cross-visit-repair.json v773, interpolation-ledger.json v774 e numerical.zip v785.
