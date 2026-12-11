# BKL-046 — Maschera ottica SHASSA su M8–M20

Su DSG-Shared ho ricalcolato le mediane Hα del campo SHASSA 153 per tutte le 192 celle dai FITS archiviati. A ciascun raggio ho escluso le 48 celle più luminose, con spareggi risolti dall'indice di cella. Ho fissato le maschere prima di leggere le pose di M8–M20. Le due maschere condividono 46 esclusioni su 48. Il criterio di supporto richiede almeno 12 celle per lato in ognuna delle partizioni fissate.

| Maschera | Celle conservate | Celle nel bordo sinistro | Casi valutabili | Offset entro 5% | Piano entro 5% |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHASSA, raggio 2′ | 144 | 9 | 0/189 | 0 | 0 |
| SHASSA, raggio 4′ | 144 | 10 | 0/189 | 0 | 0 |
| Esclusione geometrica di 48 celle | 144 | 18 | 189/189 | 0 | 0 |
| Tutte le celle | 192 | 24 | 189/189 | 0 | 0 |
| Esclusione basata sulla forma iniettata | Dipende dalla forma | Dipende dalla forma | 54/189 | 54 | 54 |

Su M8–M20 il quarto più luminoso di SHASSA concentra le esclusioni sul bordo sinistro. A parità di celle conservate, l'esclusione geometrica mantiene il supporto ma non preserva nessuna delle iniezioni entro la tolleranza. Il controllo che usa la forma iniettata conserva i due filamenti corti centrati e d'angolo in tutte le 27 coppie per forma. Usa la verità dell'iniezione e serve a misurare il limite del metodo. Nel precedente controllo di IC 1805, la maschera MDW aveva supporto e nessun caso rientrava nella tolleranza. [Controllo MDW di IC 1805](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/9580ee48c2c1c679db68351cd7cf057145d71656)

Le 945 valutazioni di politica, profilo e coppia includono le astensioni, e due esecuzioni hanno prodotto rapporti identici. SHASSA è un'osservazione ottica indipendente in banda Hα. Il segnale misurato nel test resta un'iniezione digitale a 2 ADU. Servono ancora una verifica fotometrica del segnale reale e la prova nativa con PixInsight. DIFFUSE_BACKGROUND/1 e /3 restano aperti.

Il programma `misura.py` riusa gli archivi SHASSA e la procedura di allineamento del trasferimento v154, tutti fissati nel protocollo o in quello precedente. Riceve la directory dell'output con il protocollo, gli archivi SHASSA di riferimento e geometria, il fascicolo estratto del trasferimento v154, l'archivio delle pose M8–M20, i due riferimenti storici M8–M20 e le librerie già verificate nel trasferimento v154. Usare Python con `-I -S -B` e un prefisso cache vuoto. [Fascicolo del trasferimento v154](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/0f45c848402e88ef26b3cdb2248548ee5d574bc0)

Rapporto SHA-256 `059cb118f44f2415caa9d2d4b9447ae67bfab25e1ca57225e392fcb16b34f3b0`. L'archivio `BKL046-M8-M20-SHASSA-maschera-fissa-v1.zip` è stato verificato su H fisico. SHA-256 `7b48a12735e826657c9c6b457cc889867df6762d9395e17c71100340bb57164f`.
