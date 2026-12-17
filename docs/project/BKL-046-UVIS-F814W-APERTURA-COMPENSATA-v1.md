# BKL-046 · UVIS F814W, risposta dell'apertura compensata

Il controllo usa la PSF empirica standard STScI e la libreria con variazione del fuoco, per 56 posizioni, 25 fasi subpixel e due raggi. I nodi sono campionati nella griglia del rivelatore. Su 30.800 valutazioni di modello l'anello rimuove fra 0,24% e 1,71% del segnale stimato nel nucleo. Il raggio di 9 pixel conserva un riferimento radiale tabulato. Parte del suo anello supera il supporto completo delle PSF empiriche. [PSF UVIS STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf)

A 5 pixel la mediana dell'energia efficace stimata è 0,828–0,833, ancorata ai valori circolari F814W dell'appendice STScI 2026. La stima combina la frazione di energia tabulata con il termine discreto dell'anello. Per il riferimento 007 su UVIS2, il rapporto conserva anche la diminuzione locale da 0,9140 a 0,9127 fra 0,48 e 0,51 secondi d'arco. I valori pubblicati sono riportati senza forzarne la monotonia. [Curve di energia racchiusa STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-encircled-energy)

Il conteggio di pixel validi permette l'esclusione del singolo pixel più luminoso. In questo controllo tale esclusione riduce la risposta dell'apertura fino al 22,3%. A 5 pixel la riduzione mediana varia fra circa 14% e 15%. Un limite sulla sola frazione di pixel validi lascia quindi passare maschere con perdita concentrata sul picco. La correzione per sorgenti puntiformi richiede una verifica del supporto pesato dalla PSF o un veto dedicato, da provare sulle maschere DQ effettive prima dell'impiego.

I risultati sono valutazioni delle librerie, riprodotte byte per byte. Non stabiliscono il flusso assoluto o la distribuzione osservata della perdita di picchi. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | c9317f0317fab8ef41807071e25772ec6443d5141d0a05af9b81049b64665881 |
| Rapporto | b079f2790cf270673230da9763550a6a799a90a7657270a8af7e2bd025fac77e |
| Protocollo | ffe1ac2ebfbf9e39abe08c904bd0e02fed00a96033effc33de327d002fa49764 |
