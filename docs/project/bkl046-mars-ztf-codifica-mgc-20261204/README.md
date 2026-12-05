# BKL-046 MARS · Codifica DN e saturazione nella correzione MGC

Il sorgente installato del wrapper verifica la geometria, usa zero come sentinella di mancata copertura e limita il risultato a [0,1]. L'analisi rilegge integralmente i quattro FITS e usa i campioni DQ=0 come supporto del solo controllo offline. Passando i valori DN grezzi al calcolo di limitazione si perderebbero quasi tutti i campioni validi, già con un modello nullo.

| Campo | Campioni DQ=0 | Campioni grezzi fuori da [0,1] | Errore massimo della conversione float32 |
| --- | ---: | ---: | ---: |
| Orion | 8.813.808 | 8.813.146 | 0,0000611 DN |
| M20 | 8.744.264 | 8.743.740 | 0,0001221 DN |

La codifica già prevista dall'oracolo usa guadagno 131.072 DN per unità codificata e zero a −1.024 DN. Su entrambi i campi tutti i campioni validi cadono all'interno dell'intervallo. I due modelli additivi sintetici da 64 e 512 DN si applicano senza saturazione, con errore numerico al massimo 0,000241 DN. Il controllo estremo da 131.072 DN fa scattare la saturazione su oltre 4,2 milioni di campioni in ciascun campo. I due rapporti replicati sono identici.

Il lanciatore dovrà vincolare codifica, metadati SPFC, maschera e unità del modello nella stessa fase. Prima di applicare un modello dovrà calcolare il margine effettivo e attestare che nessun campione valido viene confuso con la sentinella zero. Il controllo offline non autorizza a ricodificare una vista già calibrata riutilizzandone i metadati SPFC. Nessun avvio PixInsight o richiesta R4.
