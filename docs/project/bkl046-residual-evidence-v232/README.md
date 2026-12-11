# BKL-046 · Covarianza di fondo su otto campi IGAPS

Ho applicato gli stimatori congelati in v231 a otto coppie di pose già archiviate, quattro per epoca. Nessuna delle sedici pose coincide con le quattro pose del campo 0834. Ho mantenuto le selezioni originali e confrontato la covarianza nulla con quella stimata usando le stesse varianze marginali di addestramento.

| Addestramento | Apertura | Migliora solo la differenza | Migliora solo la somma | Migliorano entrambe | Nessun miglioramento | Senza stima |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0834, stesso anno | 3×3 | 6 | 2 | 0 | 0 | 0 |
| 0834, stesso anno | 7×7 | 6 | 2 | 0 | 0 | 0 |
| 0834, altro anno | 3×3 | 5 | 2 | 0 | 1 | 0 |
| 0834, altro anno | 7×7 | 6 | 2 | 0 | 0 | 0 |
| Locale, CCD esclusi | 3×3 | 5 | 0 | 2 | 0 | 1 |
| Locale, CCD esclusi | 7×7 | 6 | 0 | 1 | 0 | 1 |

Il miglioramento è una riduzione dell'errore relativo assoluto mediano per campo. La stima locale esclude ogni riquadro che condivide il CCD della posa di riferimento o il CCD della posa appaiata del gruppo da predire. Il campo 0023 ha otto riquadri selezionati e nessun gruppo con almeno otto riquadri di addestramento disgiunti. Il rapporto conserva copertura, rifiuti, errori e predizioni per tutte le aperture, inclusa 1×1.

La stessa correzione può aiutare la differenza e peggiorare la somma, anche su pose distinte da quelle di riferimento. La selezione sul campo 0834 usa una maschera Gaia diversa da quella dei campi esterni. Gli otto campi erano già acquisiti e analizzati per altri confronti. Restano aperte la separazione del rumore del rivelatore, l'incertezza nel dominio fisico e la prova con il ricampionamento nativo.
