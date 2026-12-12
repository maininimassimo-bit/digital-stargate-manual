# BKL-046 · Compatibilità delle covarianze fra release GaiaXPy su dati DR3 reali

È stato calibrato l'XML originale della sorgente Gaia DR3 4458990005388621952, estratto dallo stesso ZIP fissato nel caso v571. Le tre wheel hanno impronte distinte e condividono le stesse dipendenze su DSG‑Shared. Ogni versione è caricata in un proprio processo. Le chiamate di rete sono bloccate. In 2.1.2 è intervenuto il percorso di recupero già previsto da astroquery dopo il blocco del messaggio informativo all'importazione. Nessuna versione ha tentato una connessione durante la calibrazione del file locale.

| Release | Lunghezze d'onda, flusso ed errori | Autovalore minimo della correlazione | Scarto relativo della covarianza dalla propagazione condizionale |
| --- | --- | ---: | ---: |
| 2.1.2 | Identici | −0,09416 | 0,55308% |
| 2.1.5 | Identici | −0,09416 | 0,55308% |
| 2.2.0 | Identici | −4,58 × 10⁻¹⁵ | 2,97 × 10⁻¹⁶ |

Le 2.1.x coincidono anche nelle correlazioni. La 2.2.0 cambia 1.362 delle 58.653 correlazioni oltre 10⁻¹² in valore assoluto. La variazione massima è 0,38725 tra 614 e 642 nm. Un secondo programma calcola la varianza lungo l'autovettore minimo della matrice storica. Per quella combinazione dei campioni standardizzati la varianza passa da −0,09416 a +0,22380. Il difetto infatti persiste anche quando i flussi e gli errori individuali coincidono. In tutte le versioni i FITS riletti coincidono con l'API alla precisione del formato.

Il primo tentativo sullo ZIP resta archiviato. GaiaXPy 2.1.5 non accetta direttamente lo ZIP e la 2.1.2 si fermava al messaggio informativo quando il controllo di rete lanciava un errore non gestito da astroquery. La prova comparabile usa gli stessi byte XML e il recupero già presente a importazione. Il campione comprende una sorgente e la propagazione di riferimento rimane condizionale. La validazione fisica e il comportamento delle versioni di PixInsight restano aperti.

[Rapporto XML a tre versioni](riscontro-api-xml.json) · [Confronto degli array](riscontro-array.json) · [Verificatore API](verifica-xml.py)