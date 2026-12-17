# M8 · Trasferimento spettrale tra prodotti MUSE su riquadri esclusi

Si usano i tre FITS originali e gli stessi riquadri dei precedenti controlli. La stima usa i riquadri di addestramento. L'errore si valuta su riquadri esclusi con fascia di separazione spaziale. Si confrontano identità, traslazione entro ±1,25 Å, guadagno positivo e traslazione più guadagno. Il post-trattamento è limitato ai modelli dichiarati, con sottrazione affine del continuo in finestre fisse. Sono valutabili otto divisioni su 24. Il rapporto conserva le 16 divisioni con supporto insufficiente e i rifiuti dei guadagni non positivi.

| Coppia | Traslazione | Guadagno | Traslazione + guadagno |
| --- | ---: | ---: | ---: |
| 1 settembre / 30 agosto | 0,964 · 4/4 | 0,997 · 2/3 | 0,974 · 2/4 |
| 1 settembre / 31 agosto | 0,956 · 4/4 | 0,612 · 4/4 | 0,617 · 4/4 |

I valori sono la mediana dell'RMS sui riquadri esclusi divisa per l'RMS dell'identità, seguita dalle divisioni migliorate su quelle valutabili. Nella seconda coppia la stima del guadagno da Hα migliora anche il doppietto [N II] escluso, con rapporto mediano 0,495. Nella prima coppia il guadagno varia molto ed è respinto in una divisione. La traslazione stimata da Hα dà per il doppietto della prima coppia un rapporto mediano 1,004.

Il controllo esplorativo sostituisce la traslazione con una sfocatura simmetrica senza spostamento e con la stessa varianza del kernel dell'interpolazione lineare. Nella seconda coppia la sfocatura eguaglia o supera la traslazione in due divisioni su quattro. Nella prima la traslazione risulta migliore in tutte e quattro. Le traslazioni stimate variano anche di segno. Il miglioramento modesto da traslazione non è una misura indipendente della registrazione in lunghezza d'onda. Guadagno, riduzione, copertura e PSF restano da qualificare.

Le esecuzioni dai FITS su H: e dal pacchetto K: hanno riprodotto sia gli spettri appaiati sia il rapporto finale byte per byte. Con Python 3.12 e il runtime NumPy/Astropy fissato, eseguire acquisisci.py con runtime, directory dei FITS, directory baseline, directory precedente e un nuovo output. Eseguire misura.py con runtime, spettri, relativo SHA-256, rapporto dei fold spaziali e un nuovo output. OPENBLAS_NUM_THREADS vale 1. Nessuna prova PixInsight o chiusura scientifica.