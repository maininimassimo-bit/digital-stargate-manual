# BKL-046 · Rendiconto v301

Il rendiconto collega il confronto della scala del rumore fra M20 e Orione alla calibrazione su altre notti dello stesso campo. Fra i due campi il trasferimento raramente migliora la stima. Con il fit sui pixel originali e una calibrazione ricavata da altre coppie M20, la stima migliora in quattro casi su cinque su entrambe le griglie; lo stesso confronto a Orione peggiora l'errore mediano. Restano da verificare altre notti di Orione e gli esiti PixInsight.

Il collaudo SCM da usare su DSG-Shared e la v2, che corregge la lettura del manifest in Windows PowerShell 5.1. Sono stati verificati i 13 membri in contesto ordinario; l'esecuzione elevata in Sessione 0 e la rilettura indipendente del riscontro restano da completare.

La build controlla le sei fonti, ripristina il rendiconto v300 invertendo solo le modifiche previste e riproduce i due file finali byte per byte. Restano aperti 25 assi scientifici in sette famiglie e 19 criteri Owner. Le condizioni di consegna delle evidenze storiche sono conservate.

Per riprodurre, salvare in fonti/<chiave>.json i file elencati in fonti.json sotto docs/project, usando i commit indicati. Eseguire consolida.py con la cartella del pacchetto e una cartella di destinazione inesistente.