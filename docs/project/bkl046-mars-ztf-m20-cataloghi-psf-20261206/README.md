# Controllo fotometrico M20 con i cataloghi PSF ZTF

Si usano i quattro cataloghi PSF pubblici delle stesse esposizioni M20 e il precedente elenco stellare. Il confronto richiede una corrispondenza univoca entro 1,4 arcosecondi, nessuna seconda sorgente entro 2 arcosecondi, SNR almeno 20, chi positivo al più 2 e assenza di flag di contaminazione. La fotometria strumentale del catalogo viene verificata rispetto a -2,5 log10 del flusso. Il rapporto confronta lo zero point delle intestazioni con una correzione scalare stimata negli altri settori, senza applicare termini di colore.

| Coppia | Stelle appaiate nei cataloghi | Stelle ammesse dal confronto di apertura ma fuori dal supporto del test con guardia 2 | P90 da zero point nel sottocampione | P90 con scala stimata nel sottocampione |
| --- | ---: | ---: | ---: | ---: |
| 2018-06-19 / 2018-06-22 | 222 | 39 | 0,0225–0,0302 mag | 0,0330–0,0336 mag |
| 2018-07-08 / 2018-07-09 | 260 | 50 | 0,0623–0,0697 mag | 0,0458–0,0524 mag |

Entrambi i sottocampioni consentono una verifica con almeno cinque stelle per metà. La correzione dal settore opposto riduce il P90 nella seconda coppia e lo aumenta nella prima. I cataloghi sono una misura PSF alternativa sulle stesse esposizioni. Il risultato non aggiunge una replica su altre notti e non stima l'efficacia del kernel nativo nei casi esclusi dalla fotometria d'apertura. [Definizioni ZTF, sezione 10.6](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78)

Per riprodurre usare l'ambiente e i dossier del controllo M20 da 1800 arcosecondi. Lo script confronta-cataloghi.py riceve la radice dei dossier, la cartella di questo controllo e un nuovo percorso di uscita. Le due esecuzioni hanno prodotto lo stesso SHA-256 8148a5c881fed26de1fcccfe1afbcea0ac07d623e90fed41c36d9ca4dfa91da9.
