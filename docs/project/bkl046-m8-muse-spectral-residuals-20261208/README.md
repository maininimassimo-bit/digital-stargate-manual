# M8 · Residui spettrali nei nuclei e nelle ali delle righe MUSE

Sono stati rigiocati i tre FITS originali. Il calcolo ritrova riquadri, campioni validi e misure precedenti sul reticolo comune. Per ogni riquadro calcola il residuo spettrale tra i due cubi e sottrae un continuo affine stimato nelle finestre fissate 6506–6528 Å e 6602–6625 Å. I nuclei sono entro 1,875 Å dal centro di laboratorio. Le ali arrivano a 4,5 Å. L'RMS è normalizzato per il numero di canali, così le finestre di diversa larghezza hanno la stessa scala per canale.

| Coppia con supporto sufficiente | Riquadri nelle due fasi | Rapporto RMS nucleo/ali Hα | [N II] 6548 | [N II] 6583 |
| --- | ---: | ---: | ---: | ---: |
| 1 settembre / 30 agosto | 15 / 16 | 4,89–7,01 | 6,76–6,77 | 5,18–5,68 |
| 1 settembre / 31 agosto | 29 / 15 | 4,38–5,01 | 5,63–5,66 | 5,64–5,71 |

Nelle regioni con supporto sufficiente, l'RMS grezzo nelle finestre di continuo varia da 0,0029 a 0,0054 nelle unità scalate del rapporto. L'RMS dei nuclei dopo la sottrazione del continuo va da 0,206 a 1,505. La coppia 30–31 agosto ha soltanto due riquadri per fase. Il rapporto conserva quei casi e tutti i residui per riquadro. Le fasi riusano lo stesso cielo e le date in tabella identificano i prodotti.

Il risultato localizza una differenza spettrale. Non separa contributi di risposta, PSF, riduzione o astrometria. Non stima l'incertezza indipendente né la calibrazione assoluta. Nessuna prova PixInsight.

Riproduzione con Python 3.12 e il runtime NumPy/Astropy già fissato. Passare a misura.py runtime, directory dei tre FITS, directory baseline, nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. L'esecuzione dai FITS su H: e quella dai FITS riletti dal pacchetto K: hanno prodotto SHA-256 9DF2D42439944990099557293D142D2A28639D65A58074153C8055049C644D22. Astropy ha segnalato la normalizzazione della grafia dell'unità Å in negoziazione WCS. [Rapporto delle sovrapposizioni](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/ee3f70cd4cdb69009647767cbeddef5338ce3131/docs/project/bkl046-m8-muse-common-sky-20261208/riscontro-finale.json)