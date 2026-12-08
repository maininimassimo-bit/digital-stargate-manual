# BKL-046 · ZTF M20, copertura completa del piano 2020–2025

Sono disponibili tutti i 112 prodotti delle 28 coppie congelate. Due maschere del primo tentativo coprivano solo 4,28″ a causa di una sostituzione errata nella richiesta. I due record avevano zero punti comuni. Il recupero corretto ha usato ritagli di almeno 270″ e ha passato la griglia, le soglie e i controlli già fissati. [Recupero iniziale](ingressi/recupero-7.json) · [Recupero corretto](ingressi/recupero-8.json) · [API IRSA](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html#cutouts)

| Gruppo | Coppie complete | Differenza locale mediana (DN) | Coppie positive |
| --- | ---: | ---: | ---: |
| Luna alta contro Luna sotto l'orizzonte | 21 / 21 | +873,68 | 21 |
| Controlli con Luna sotto l'orizzonte in entrambe le visite | 7 / 7 | −9,46 | 2 |

Entrambi i gruppi sono misurabili nel 2023, 2024 e 2025. In ciascuno dei tre anni la mediana dell'intensità delle coppie lunari supera quella dei controlli. Dodici coppie lunari su 21 vengono dal 2025. Le mediane del piano sono ora osservate direttamente. Le differenze di calendario, qualità e condizioni d'osservazione continuano a limitare l'attribuzione causale. [Intensità](riscontro.json) · [Limiti del piano](limiti.json)

Per il rumore fra scale sullo stesso supporto comune, la mediana del contrasto robusto è +25,36 DN² nelle 21 coppie lunari e +3,52 DN² nei sette controlli. Con i secondi momenti corretti per la struttura condivisa, le mediane diventano +5,44 e +6,55 DN². La conclusione sul confronto tra gruppi dipende dallo stimatore. Restano da qualificare PSF e campionamento. [Misura robusta](rumore/riscontro.json) · [Secondi momenti](rumore/covarianza.json)

Le tre misure sono state ripetute con file identici e verificate sui record precedenti. L'archivio incrementale contiene gli otto FITS recuperati. Per la riproduzione, aggiungerli con i due manifest agli ingressi del piano precedente. Eseguire misura.py con gli ingressi, il campionatore locale 2019 e un nuovo output. Salvare tale output negli ingressi come riscontro-finale.json. Eseguire rumore/misura.py con la directory rumore, gli ingressi e il percorso rumore/riscontro.json. Eseguire poi rumore/covarianza.py con le stesse directory e un percorso d'uscita nuovo. Nessuna prova nativa o chiusura scientifica. [Piano e ingressi precedenti](../bkl046-ztf-m20-final-dark-control-20261208/README.md)