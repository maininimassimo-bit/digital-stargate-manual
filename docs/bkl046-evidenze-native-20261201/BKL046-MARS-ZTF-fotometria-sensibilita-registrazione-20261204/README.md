# Sensibilità della fotometria appaiata allo spostamento residuo

Sulle pose ZTF archiviate di Orione e M20 si lascia intatto il riferimento. La copia di prova riceve un guadagno del 2%, un livello additivo di 25 DN e uno spostamento subpixel noto in otto direzioni. L'interpolazione è bilineare. Le maschere usano l'unione dei flag dei pixel contribuenti e il fondo è stimato sul supporto comune con la regola del protocollo candidato. A spostamento zero si riottengono le 224 stelle ammesse in Orione e le 307 in M20 previste dal banco appaiato. Per spostamenti non nulli passano in tutte le direzioni 199 e 300 stelle rispettivamente.

| Spostamento | Orione, r=3 | Orione, r=7 | M20, r=3 | M20, r=7 |
|---:|---:|---:|---:|---:|
| 0,005 px | 0,069 | 0,018 | 0,080 | 0,082 |
| 0,010 px | 0,141 | 0,030 | 0,161 | 0,144 |
| 0,025 px | 0,351 | 0,066 | 0,393 | 0,297 |
| 0,050 px | 0,705 | 0,090 | 0,793 | 0,437 |
| 0,100 px | 1,404 | 0,147 | 1,594 | 0,578 |

La tabella riporta il peggior P90 direzionale dell'errore assoluto sul guadagno, in punti percentuali, calcolato sulle stelle ammesse nella rispettiva direzione. Il JSON conserva anche il risultato calcolato sul gruppo fisso di stelle ammesse in tutte le direzioni. Il banco quantifica quanto registrazione, apertura e maschera possano influire insieme sul confronto. La futura prova deve ancora misurare la registrazione effettiva sui pixel nativi e usare le tolleranze revisionate. Il tipo di interpolazione e i due campi delimitano il risultato.

Il codice e il rapporto sono archiviati su H:. Due repliche hanno prodotto lo SHA-256 105EEBD3C10E1D171E7354A89964450A1E77D2FBC959C7ADACDCBF56C49F3F06. Nessun avvio PixInsight e nessuna nuova chiusura scientifica per questo banco.
