# BKL-046 · Copertura WFC3 del campo SDSS J134305.302+270623.97 e riepilogo delle cinque visite

Ho verificato le nove pose FLC su UVIS2 della visita ido202, programma 15355. I file F606W coprono l’intero chip UVIS2. I file F438W e F814W usano sottofinestre da 513 × 512 pixel. Proiettando la griglia interna della prima F606W, con passo di 8 pixel e margine di 40, risultano coperti in comune 2.819 dei 123.994 punti, pari al 2,27%. La copertura comune delle triplette è di 2.819 punti per F438W, 123.283 per F606W e 2.820 per F814W. [Acquisizione](acquisizione.json) · [Rapporto WCS](riscontro.json)

Una sola delle otto sorgenti Gaia DR3 estratte cade nell’area comune. I primi veto nelle nove valutazioni sono quattro per qualità del nucleo e cinque per spostamento del picco. Il rapporto per sorgente e il controllo di copertura sono stati riprodotti byte per byte. [Protocollo](protocollo.json) · [Ricevuta Gaia](gaia-custodia.json)

| Visita | Selezione iniziale | Candidati in copertura comune | Sorgenti ammesse |
| --- | --- | ---: | ---: |
| M15 | Massimi locali | 17.157 | 0 |
| SN 2002hh | Gaia DR3 | 38 | 0 |
| SN 2004et | Gaia DR3 | 26 | 0 |
| SN 2009ib | Gaia DR3 | 7 | 0 |
| SDSS J134305.302+270623.97 | Gaia DR3 | 1 | 0 |

Il riepilogo verifica le impronte dei cinque rapporti e che coprano tutte le visite selezionate dalle intestazioni. La prova delimita la disponibilità di un campione per il controllo della ripetibilità dei picchi in questi cinque campi. Il confronto precedente nello Stephan’s Quintet resta diagnostico. L’asse FILTER_COLOR/2 resta aperto nel rendiconto e la validazione delle perturbazioni di filtro e QE conserva i propri criteri. [Riconciliazione](riconciliazione.json) · [Preselezione dalle associazioni](../bkl046-wfc3-association-triplets-v1/README.md)

Questo lavoro usa dati della missione Gaia dell’ESA, elaborati dal Data Processing and Analysis Consortium (DPAC). I finanziamenti per il DPAC sono stati forniti dalle istituzioni nazionali, in particolare dalle partecipanti al Gaia Multilateral Agreement. [Servizio Gaia ARI Heidelberg](https://gaia.ari.uni-heidelberg.de/)
