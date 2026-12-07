# BKL-046 · Controllo indipendente con SuperCOSMOS sul campo ZTF etichettato M20

La ricerca SIAP sul puntamento effettivo ha restituito la coppia UKST del campo 794. Sono state usate la lastra Hα in banda 19381 del 4 giugno 2002 e la lastra Short Red 18557 del 18 agosto 1999. A parità di supporto, si confrontano separatamente il rapporto con Hα SHASSA e quello con la lastra UKST in banda. Per ciascuno dei 371 pixel SHASSA, il confronto usa la mediana sulla medesima griglia 17×17 proiettata in entrambe le lastre. Tutti i 107.219 campioni comuni sono finiti.

Il servizio ha restituito ritagli gzip con meno righe di quelle dichiarate nel FITS. In questo controllo si leggono le 1.919 righe intere disponibili su 1.930, conservando il WCS tangente esplicito. Un ritaglio da 0,1° richiesto separatamente ha confermato 4.020 valori identici per lastra sul supporto sovrapposto. Nessun campione mancante entra nelle misure. I FITS originali, entrambi i VOTable e le impronte sono conservati nell'archivio H/K.

Dopo il piano affine stimato negli altri quadranti, la correlazione di rango ZTF r–SHASSA Hα passa da circa 0,48 a 0,18 nell'apertura centrale larga e da 0,62 a −0,08 nell'apertura periferica larga quando si aggiunge Short Red. La correlazione ZTF r–UKST Hα in banda passa rispettivamente da 0,69 a 0,01 e da 0,78 a 0,09. Sotto lo stesso controllo, SHASSA Hα e UKST Hα in banda restano correlati nei due campi larghi, a circa 0,58 e 0,39. I risultati si riferiscono a questi dati e a questo modello condizionale.

Short Red è una banda fotografica larga che comprende Hα. Il suo segnale può rimuovere parte della riga insieme al continuo. Le esposizioni risalgono a epoche diverse e il test usa valori relativi senza calibrazione assoluta o corrispondenza esatta della risposta angolare. Il criterio scientifico resta aperto. I due replay hanno dato byte identici.

- [Servizio SIAP SuperCOSMOS](https://dc.g-vo.org/rr/q/lp/custom/wfau.roe.ac.uk/sss-siap)
- [Parker et al., AAO/UKST SuperCOSMOS Hα Survey](https://academic.oup.com/mnras/article/362/2/689/1018826)
- [Controllo con le finestre fuori riga di SHASSA](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b7a0dcb0fdf6560d5b0efc48c4a84b9242439b27)
