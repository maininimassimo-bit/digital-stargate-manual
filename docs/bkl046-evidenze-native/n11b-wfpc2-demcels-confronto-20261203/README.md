# BKL-046 · Confronto indipendente HST e DeMCELS a N11B

L'archivio HLA ha restituito il prodotto combinato F656N `hst_06698_01_wfpc2_f656n_wf` del programma HST 6698. Gli header identificano le due pose WFPC2 della stessa visita del 1999. Il FITS da 48.078.720 byte è conservato su H:. Il confronto ricampiona le  aperture DeMCELS già fissate, usa WHT positivo e verifica i bit CTX per le due pose. [Descrizione delle osservazioni NASA](https://science.nasa.gov/asset/hubble/n11-the-second-largest-star-formation-region-in-the-large-magellanic-cloud/) · [FITS HLA](https://hla.stsci.edu/cgi-bin/getdata.cgi?config=ops&dataset=hst_06698_01_wfpc2_f656n_wf)

| Apertura senza sfocatura aggiunta | WFPC2 F656N | DeMCELS T11 | DeMCELS T12 |
| --- | ---: | ---: | ---: |
| 3″ | −0,06218 conteggi/s | −86,27 DN | −93,14 DN |
| 5″ | +0,02298 conteggi/s | +43,74 DN | +39,41 DN |

WFPC2 e le due tessere DeMCELS concordano sul segno in tutti i 24 casi con almeno il 50% di copertura sia in apertura sia nell'anello. Otto casi restano sotto soglia quando si esigono entrambe le pose WFPC2 e si aggiunge una sfocatura da 0,9″ o 1,1″. Non contribuiscono al conteggio. Le combinazioni condividono la stessa visita HST e gli stessi prodotti DeMCELS.

Il risultato verifica il cambio di segno al variare del raggio in un'osservazione indipendente. Le ampiezze sono nelle unità dei prodotti e non sono confrontate come flussi fisici. Il filtro F656N include continuo ed emissione residua di [N II]. La sfocatura è una prova di sensibilità, senza una PSF comune qualificata. [Analisi originale delle pose WFPC2](https://doi.org/10.1086/322067)

Per riprodurre usare `confronta.py` con cartella di uscita contenente il FITS e la risposta SIA, runtime con NumPy e Astropy, cartella contenente SciPy e radice dell'archivio coordinatore. Nessun avvio PixInsight.
