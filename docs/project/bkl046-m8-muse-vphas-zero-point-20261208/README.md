# M8 · Verifica della scala ADU prevista dal punto zero NB659

Per i 396 riquadri appaiati si integra lo spettro MUSE con la curva di laboratorio NB659 del segmento B e ponderazione fotonica. Si usa il rapporto fra aree dei pixel CCD e MUSE di 1,13724 e la normalizzazione sintetica Vega CALSPEC. Nel FITS VPHAS+ del CCD #79, PHOTZP vale 26,81619. MAGZPT, 120 s di esposizione e il termine di estinzione forniscono 26,81603. La ricostruzione è coerente con i valori dell'header, che riguardano il punto zero di sorgenti puntiformi. I valori Vega 0 e 0,03 mag sono scenari di sensibilità.

La frazione di peso fotonico fuori dal ritaglio MUSE è circa 2,22% per la curva media e 1,60–5,33% per le traslazioni del segmento. Il confronto include coda troncata, estensione a continuo costante e affine. In ogni modello si addestra il piano additivo sugli altri puntamenti, eliminando riquadri distanti meno di 8″ dal campo escluso. La scala da header è confrontata con un coefficiente libero stimato sugli stessi riquadri di addestramento.

| Puntamento escluso | Fattore libero sul modello nominale | RMS con scala da header → RMS con scala libera, ADU | Mediana dei rapporti di contrasto locale misurato/previsto |
| --- | ---: | ---: | ---: |
| ADP.2023-08-30T11:07:04.738 | 2,59 | 399 → 1189 | 0,86 |
| ADP.2023-08-31T15:47:56.161 | 0,72 | 1703 → 1830 | 1,79 |
| ADP.2023-09-01T12:56:41.557 | 2,52 | 1141 → 739 | 0,08 |

Il modello nominale usa la curva media, coda affine e Vega 0 mag. Il contrasto locale usa coppie con distanza 7,5–12,5″ nel quartile di differenze previste più alte. Le coppie possono condividere riquadri. Gli scenari sulle code e sul punto zero non rendono stabile il fattore di scala nei tre puntamenti. La verifica riguarda la consistenza del modello con i conteggi misurati. Il risultato lascia aperte la risposta locale, la corrispondenza delle PSF, il fondo diffuso e la fotometria assoluta.

Le due esecuzioni producono SHA-256 29e35ad0228199dfb6b7670928f817c9fc8ae09b6f4b6f94dfd0dabc5f815af0. Nessuna prova PixInsight.
