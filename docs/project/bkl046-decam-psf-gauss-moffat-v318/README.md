# BKL-046 — Recupero di profili gaussiani e Moffat sui fondi DECam

Il test inietta profili integrati sui pixel in immagini reali S12 di M83 e NGC 1365. Per ogni famiglia prova FWHM 1,2 e 3 pixel, due fasi subpixel e un flusso totale fissato a 10.000 unità. Sono misurate 760 delle 768 iniezioni. Le altre otto sono escluse dal controllo DQ.

| Profilo a FWHM 3 px | M83, P90 errore assoluto sull'apertura | NGC 1365, P90 errore assoluto sull'apertura |
| --- | ---: | ---: |
| Gaussiana | 3,20–3,55% | 2,52–2,64% |
| Moffat, beta 2,5 | 4,50–5,00% | 4,61–4,72% |

Il riferimento è l'integrale continuo entro il raggio di 5 px. Nel controllo Moffat largo senza fondo reale, l'apertura discreta da sola perde lo 0,29–0,39%. Con la sottrazione del fondo nell'anello perde l'1,60–1,79%. Il controllo gaussiano stretto al centro non fornisce un flusso discreto con quell'anello perché il clipping lascia supporto insufficiente. Sono conservati sia l'astensione sia il controllo separato della sola apertura. I profili sono imposti e non misurano la PSF reale del rivelatore. Replica identica byte per byte.
