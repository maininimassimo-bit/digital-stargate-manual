# BKL-046 · UVIS F814W, omissione controllata su stelle osservate

È stata cercata una misura di riferimento con nucleo e anello DQ integri, SNR almeno 30 e picco entro tre pixel dalla posizione Gaia. Il campione iniziale Gaia DR3 con G ≤ 19,5 non ha fornito aperture idonee nei 16 FITS di quattro campi. La ricerca successiva fino a G = 21 preserva le stesse condizioni di selezione e fornisce cinque misure su tre sorgenti distinte in NGC 3972 e NGC 5584. Le posizioni Gaia sono quelle di riferimento, senza propagazione del moto proprio.

Il controfattuale usa gli stessi pixel dell'immagine, la mappa di area del chip e lo stesso anello. Si omette il pixel più luminoso del nucleo oppure un pixel al bordo lungo l'asse x. In entrambi i casi la maschera controllata conserva più dell'80% del nucleo. Il veto pesato dalla PSF usa la soglia diagnostica del 97% già fissata. [Verifica precedente](BKL-046-UVIS-F814W-DQ-VETO-VERIFICA-v1.md)

| Omissione | Misure con perdita osservata sopra il 5% | Perdita osservata | Decisione pesata |
| --- | ---: | ---: | --- |
| Pixel più luminoso | 5/5 | 14,1–20,2% | Respinte 5/5 |
| Pixel al bordo | 0/5 | 0,13–1,50% | Mantenute 5/5 |

Le cinque misure comprendono ripetizioni e più raggi, per tre sorgenti in totale. Il controllo usa pixel stellari osservati e omissioni artificiali nelle aperture integre. La valutazione delle stelle con maschere DQ naturali e la qualifica del flusso assoluto restano aperte. I rapporti dei due campioni si riproducono byte per byte. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | a03c9497e42ad1bc6797d477a4c4b594ae5a7f11ef30a77bbdd59db078746bab |
| Rapporto G ≤ 21 | 09eeb27c679a2577c31f517aec336f11737f63301977643ee1931c1ea77ccb14 |
| Rapporto G ≤ 19,5 | b2a38842f2af5996df3a99578a772eff5403bd89a78369611dda5422f270abcf |
