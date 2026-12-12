# NGC 1850 · Copertura Gemini e verifica della traccia sulle sei pose

Le pose GS-2024B-Q-401-51 del 28 dicembre 2024 sono valutate come possibili ingressi per il confronto spettrofotometrico di Gaia 4661271076597871488. Questo rapporto documenta la copertura strumentale e il profilo spaziale grezzo.

## Calibrazione diagnostica e passabande

Un modello quadratico del mosaico GMOS-S B600 è stato stimato separatamente su quattro archi CuAr, due per impostazione, dopo sottrazione dell'overscan alle righe 830–850. Il modello include le lacune tra CCD ed esclude l'amplificatore 5. Gli agganci all'atlante CuAr sono provvisori. L'errore RMS al riesame leave-one-out delle righe associate varia da 0,47 a 0,63 Å. Questo errore descrive la coerenza interna degli agganci selezionati. Le stime del bordo rosso sono 6687,90–6688,39 Å per 510 nm e 6790,32–6790,42 Å per 520 nm. L'ultimo aggancio rosso selezionato è 6604,85 Å in tutti e quattro gli archi.

Il calcolo pesa l'intersezione con il lobo principale delle curve UVIS1 e UVIS2, delimitato all'1% del picco, e scarta quattro pixel a ciascun bordo valido. Le due interpretazioni della convenzione aria/vuoto forniscono un intervallo di sensibilità. Le curve STScI sono riferite al 26 giugno 2009 e calcolate con il rilascio fotometrico di ottobre 2020. [Tabelle STScI WFC3](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs)

| Filtro | Risultato geometrico |
| --- | --- |
| F656N | Lobo principale interamente coperto in entrambe le configurazioni, anche limitando l'integrazione alle lunghezze d'onda comprese tra le righe associate. |
| F673N | Circa 66,75–68,42% del lobo a 520 nm e meno dello 0,06% a 510 nm. La porzione stimata di F673N a 520 nm ricade oltre l'ultima riga rossa associata. |

## Riscontro sulle sei pose

L'apertura fissa di 11 righe centrata sulla traccia brillante a riga 840 è stata confrontata con un'apertura analoga centrata sulla previsione WCS del bersaglio, dopo rimozione dell'overscan e di un fondo interpolato. Si riportano le mediane sui canali utilizzati, in ADU. I valori negativi esprimono un contrasto rispetto al fondo stimato.

| Scostamento trasversale nominale | Traccia, 510 / 520 nm | Apertura WCS, 510 / 520 nm |
| --- | ---: | ---: |
| −2,122″ | −3,76 / −4,11 | −3,07 / −2,73 |
| −0,122″ | 21,04 / 22,99 | 2,58 / 3,34 |
| +1,879″ | 45,68 / 49,85 | −14,03 / −13,03 |

La traccia brillante è circa 2,17 volte più forte nel puntamento adiacente a +1,879″ che nella posa centrata secondo il WCS. La separazione lungo fenditura dalla posizione WCS resta di circa 2,15″. L'identificazione richiede una registrazione astrometrica indipendente in questo campo affollato. F656N può passare alla verifica dell'estrazione in caso di identificazione certa. Per il confronto con l'intera F673N occorre una spettroscopia con copertura rossa aggiuntiva. Nessuna chiusura scientifica è attribuita a questo riscontro.
