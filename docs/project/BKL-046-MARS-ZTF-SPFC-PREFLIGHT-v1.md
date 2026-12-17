# BKL-046 · Preflight SPFC con MARS DR2 sui campi ZTF r

La coppia Orion e M20 usa esposizioni ZTF r di 30 s sullo stesso CCD08/Q1. Sono state verificate le coppie SCI e maschera delle due pose. Il presente risultato riguarda la disponibilità e la distribuzione di sorgenti candidate per la prova SPFC. La prova in PixInsight e la misura dell'effetto di MARS restano aperte.

| Campo | Righe Gaia nel cono di analisi | Sorgenti G ≤ 17 nell’immagine | Candidati con XP campionato | Settori occupati su 16 |
| --- | ---: | ---: | ---: | ---: |
| Orion | 8 815 | 1 387 | 256 | 16 |
| M20 | 127 157 | 15 999 | 311 | 16 |

I coni TAP di Gaia DR3 (ESA/Gaia/DPAC via Gaia@AIP) coprono l'impronta campionata del WCS. Per M20, 16 risposte TAP complete hanno prodotto 103 558 righe sovrapposte, rimosse dopo verifica dell'identità di tutti i campi delle righe duplicate. I margini minimi rispetto ai limiti dei coni sui 16 641 punti WCS sono 0,0381° in Orion e 0,0187° in M20.

La selezione corregge il moto proprio disponibile, esclude vicini Gaia fino a G = 19,5 entro 10″ e verifica posizione del picco, apertura, fondo locale, saturazione e segnale. Imporre DQ = 0 portava a zero candidati in entrambi i campi perché i bit 1 e 11 marcano anche il segnale di una sorgente. La selezione li ammette e respinge tutti gli altri bit. [ZTF, specifica della maschera SCI, §10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf#page=78)

| Campo | Posizione prevista | Ciascuna traslazione di 24 px |
| --- | ---: | ---: |
| Orion | 247 su 297 | 5–8 su 297 |
| M20 | 301 su 318 | 21–32 su 318 |

Il controllo traslato usa lo stesso insieme di sorgenti campionate e isolate per i cinque posizionamenti. Il margine di bordo più ampio e l'assenza del vincolo di unicità del picco spiegano il diverso perimetro dei conteggi. Le corrispondenze alle posizioni traslate indicano coincidenze locali possibili, in particolare nel campo più affollato di M20.

Il frammento XSPD candidato deriva dalla risposta relativa SVO Palomar/ZTF.r, che comprende filtro e CCD. La lunghezza d'onda pivot è 641,7105 nm. Sono stati esplicitati la normalizzazione, i due punti terminali a trasmissione zero e la scelta di Ideal QE per evitare di contare due volte la risposta del CCD. La verifica offline non comprende l'importazione in PixInsight né la lettura del catalogo Gaia XP locale. [SVO Filter Profile Service, ZTF r](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Palomar%2FZTF.r)

Il fascicolo interno BKL046-MARS-ZTF-SPFC-preflight-v1.zip, SHA-256 `8d6c6ad6de545daf5382f1edd267998b7ece84dfe1f8463993a746193d44d1b3`, conserva input TAP, query, risultati e sorgenti. Le due selezioni, il controllo traslato e la curva sono stati rigenerati e confrontati byte per byte. Il fascicolo rimane sullo storage di progetto. Questa nota riporta gli aggregati. Nessun avvio PixInsight, nessuna ammissione e nessuna chiusura scientifica.
