# BKL-046 | Struttura stellare e dispersione delle pose lunghe

Per ciascun indicatore misurato sull'esposizione indipendente A8 da
1 s, il confronto usa 623 blocchi 4 × 4 per classe, distribuiti nelle
stesse 25 regioni. Le classi sono i quarti inferiore e superiore
definiti separatamente in ogni regione.

| Ricampionamento | Indicatore A8 | MAD classe bassa | MAD classe alta | Regioni con MAD alta maggiore |
|---|---|---:|---:|---:|
| Bilineare | Eccesso positivo | 1,796 | 1,798 | 12 su 25 |
| Bilineare | Gradiente RMS | 1,817 | 1,795 | 14 su 25 |
| Vicino più prossimo | Eccesso positivo | 1,863 | 1,812 | 14 su 25 |
| Vicino più prossimo | Gradiente RMS | 1,809 | 1,740 | 11 su 25 |

Nei blocchi già selezionati dalla maschera A8, i due indicatori
non mostrano un aumento sistematico della dispersione residua.
Il risultato riguarda soltanto la luminosità e la struttura
rimaste dopo la maschera. Le regioni provengono dalle stesse
esposizioni e non costituiscono osservazioni indipendenti.
Le copie H e K producono lo stesso risultato e riproducono
byte per byte il controllo v489.
