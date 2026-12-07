# M8 · Previsione dei conteggi NB659 dai profili di riga MUSE

Sono stati rigiocati i tre cubi MUSE e i 403 riquadri di riferimento. Per 396 riquadri si ottiene un confronto con l'immagine VPHAS+ NB659 dello stesso CCD #79. Gli stessi spaxel MUSE entrano nella media dei conteggi VPHAS+, con interpolazione bilineare e quattro vicini validi a confidenza almeno 90. L'osservazione MUSE del 2023 fornisce il continuo locale e le righe. Il FITS VPHAS+ acquisito l'11 giugno 2012 e rilasciato nel 2015 fornisce i conteggi osservati. Ogni modello usa un piano spaziale e il continuo misurato come termini di disturbo.

Si esclude a turno un puntamento MUSE intero e si rimuovono dall'addestramento i riquadri entro 8″ dai suoi riquadri di verifica. I modelli con Hα sola e con Hα+[N II] usano il medesimo supporto e lo stesso numero di coefficienti.

| Puntamento escluso | Riquadri | Spearman Hα → tripletto | RMS Hα → tripletto, ADU |
| --- | ---: | ---: | ---: |
| ADP.2023-08-30T11:07:04.738 | 135 | 0,7765 → 0,9000 | 727 → 1099 |
| ADP.2023-08-31T15:47:56.161 | 114 | 0,3842 → 0,5297 | 1958 → 1838 |
| ADP.2023-09-01T12:56:41.557 | 147 | 0,4153 → 0,4176 | 1159 → 1135 |

Il ricampionamento appaiato di blocchi di 8″, 16″ e 24″ conserva i modelli stimati. Con 1024 estrazioni per origine, la differenza di Spearman è positiva nell'intero intervallo percentile in 12 griglie su 12 per il primo puntamento, 11 su 12 per il secondo e nessuna per il terzo. L'RMS peggiora in tutte le griglie del primo, migliora in tutte nel secondo e ha segno incerto nel terzo.

Le tre previsioni con il tripletto nelle varianti di traslazione del segmento B hanno correlazione tra loro superiore a 0,9996. Il test mostra dove il termine [N II] aiuta a ordinare il segnale. La scala in ADU varia tra i puntamenti e il test non risolve la traslazione locale del filtro, la PSF comune o la calibrazione assoluta. Entrambi i rapporti sono stati riprodotti su DSG-Shared, senza prove PixInsight.
