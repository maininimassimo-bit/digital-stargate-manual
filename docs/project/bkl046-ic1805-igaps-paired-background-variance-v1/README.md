# BKL-046 · Varianza di fondo su pose IGAPS appaiate di IC 1805

Due coppie di esposizioni r del 2003 e 2013, ciascuna composta dal campo 0834 e dal puntamento 0834o della stessa notte. Riporto 0834o sulla griglia nativa di 0834 con interpolazione bilineare. Il protocollo fissa le impronte dei quattro inventari di ingresso, la soglia di confidenza, la maschera Gaia, la normalizzazione fotometrica e la sottrazione di un piano per ogni riquadro. Il rapporto dettagliato conserva le coordinate dei riquadri, i CCD, i motivi di esclusione e le misure di ciascuna apertura.

| Epoca | Riquadri | Varianza della somma / varianza della differenza, mediana per 1×1 / 3×3 / 7×7 |
| --- | ---: | --- |
| 2003 | 30 | 1,08 / 1,35 / 1,74 |
| 2013 | 218 | 1,15 / 1,46 / 2,20 |

Somma e differenza sono divise per la radice di due. Per ogni apertura verifico l'identità tra le due varianze e la covarianza misurata direttamente. Nel controllo sintetico, aggiungere lo stesso segnale alle due pose aumenta la varianza della somma e lascia invariata quella della differenza.

Una correzione della covarianza appresa dall'altra parità del reticolo riduce l'errore relativo assoluto mediano a 3×3 dal 17,7% al 12,2% nel 2003 e dal 23,0% al 17,4% nel 2013. A 7×7 sale dal 37,0% al 39,8% nel 2003 e scende dal 59,9% al 35,8% nel 2013. Il confronto diagnostico usa le varianze marginali misurate nei riquadri trattenuti. L'ultima riga del 2003 poggia su 30 riquadri selezionati e le proporzioni di esclusione differiscono tra le due epoche.

Le misure riguardano residui illuminati e comprendono i contributi di cielo, seeing, registrazione e rivelatore. Resta aperto NOISE_FLUX/3. Per qualificare una previsione servono una stima indipendente delle varianze marginali e un controllo su immagini e kernel pertinenti all'operatore nativo.
