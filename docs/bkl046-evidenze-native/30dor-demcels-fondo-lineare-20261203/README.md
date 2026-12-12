# BKL-046 · Sensibilità del contrasto al fondo di 30 Doradus

Lo script riproduce esattamente il rapporto precedente e ricalcola il contrasto sottraendo la media dell’anello dalla media dell’apertura, sugli stessi campioni validi. Quattro aperture su dodici superano la soglia congelata di copertura. Per gli otto confronti DeMCELS la differenza dei contrasti coincide con il contrasto della differenza dei prodotti entro 5,7 × 10⁻¹³ DN.

Al centro MUSE (160, 288), T08 cambia segno dopo la sottrazione del continuo a 3″ con entrambi gli stimatori. Con la media passa da −40,07 a +56,25 DN. A 5″ il cambio di segno compare solo con la mediana. Con la media il contrasto passa da −66,21 a −18,61 DN. T09 resta positivo a entrambi i raggi e tutte e quattro le esposizioni HST restano negative a entrambi i raggi con la media.

Il confronto è locale e relativo. La differenza fra i prodotti pubblicati include gli effetti della loro riduzione e non quantifica separatamente il continuo fisico. Restano da verificare la PSF, le incertezze e la trasferibilità a un altro campo. Non sono state eseguite prove native o qualifiche fotometriche assolute.

Per riprodurre usare gli stessi sette argomenti di ingresso del confronto precedente e un nuovo percorso per il rapporto. Lo script verifica le impronte del confronto precedente prima di eseguirlo. [Confronto fra prodotti](../30dor-demcels-continuo-20261203/README.md)
