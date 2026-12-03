# BKL-046 · Controlli DECam del descrittore MARS v343

Il controllo usa i due ingressi esatti del descrittore Gaia v3, nell’ordine Orion e M20. Verifica il descrittore, lo ZIP delle immagini con epoca corretta, gli SHA-256 e i checksum FITS. Entrambi gli ingressi hanno geometria TPV su 2046 × 4094 pixel ed esposizione di 150 secondi. Il catalogo è lo stesso DR2 s08 vincolato dal descrittore.

Su Orion tutti i 16.641 punti campionati ricadono nell’intersezione delle cinque bande. In ciascuna banda due tessere coprono da sole tutto il reticolo. Il minimo del migliore margine è circa 1.156 pixel nelle coordinate tessera. Su M20 nessun punto risulta coperto in alcuna banda di s08. Il test replica anche il controllo geometrico in rosso con la griglia precedente.

Il campo Orion è il controllo geometrico coperto e M20 il controllo geometrico esterno per questo file. L’esito nativo MGC e la causa diagnostica di un eventuale arresto richiedono le ricevute SPFC e MGC nello stesso tentativo e il lessico terminale revisionato. Nessuna ammissione o esecuzione nativa è stata richiesta.

Per riprodurre usare verifica.py con il verificatore geometrico precedente, il catalogo s08, il descrittore Gaia v3, lo ZIP DECam GaiaXP, le dipendenze Python e un percorso di output assente. [Verifica a cinque bande sui piloti originali](../mars-dr2-geometria-cinque-bande-20261203/README.md)
