# BKL-046 — Termine di colore PS1 nel confronto ZTF/Zubercal

Il controllo usa le stesse otto pose ZTF in r e riproduce il rapporto di abbinamento precedente. Recupera i colori Pan-STARRS1 DR2 per identificativo PS1 esatto, richiede compatibilità posizionale entro 1,2 secondi d'arco e filtra per disponibilità ed errore delle magnitudini g e r. I campioni prima e dopo sono identici e mantengono lo stesso settore nelle due pose di ogni coppia. Tutti gli otto cataloghi ZTF indicano PCOLOR g−R. Il calcolo aggiunge alla magnitudine strumentale più MAGZP il prodotto CLRCOEFF × (g−r) di ciascuna posa, senza rifare la calibrazione.

| Campo | Stelle con colore verificato per coppia | P90 del residuo Zubercal meno ZTF prima, mmag | Dopo, mmag | Coppie con P90 ridotto |
| --- | ---: | ---: | ---: | ---: |
| Orion | 362–458 | 11,90–20,84 | 10,52–20,71 | 6 su 6 |
| M20 | 2008–2232 | 10,00–17,70 | 12,28–21,34 | 0 su 6 |

Il P90 è calcolato sul residuo assoluto dopo avere sottratto la mediana. Per M20, fra 22 giugno e 8 luglio, 2.018 stelle entrano nel confronto. La variazione mediana ZTF passa da −32,67 a −17,30 mmag dopo l'applicazione del colore, mentre Zubercal dà −6,65 mmag sullo stesso campione. Il residuo centrato cresce da 17,60 a 17,97 mmag. Mediana e dispersione rispondono quindi in modo differente.

Il controllo isola l'effetto dell'applicazione del termine pubblicato, con dati PS1 e detezioni ZTF condivise dalle calibrazioni. I rapporti fra coppie riusano le stesse pose. Resta aperta l'attribuzione del residuo a una specifica componente fisica e resta da recuperare lo starflat 28025. Nessuna prova nativa e nessuna chiusura scientifica. [Equazione di calibrazione ZTF, § 10.1.1](https://web.ipac.caltech.edu/staff/fmasci/ztf/ztf_pipelines_deliverables.pdf#page=74) · [API Pan-STARRS MAST](https://catalogs.mast.stsci.edu/docs/panstarrs.html)

Per riprodurre da DSG-Shared, eseguire misura.py con la radice del pacchetto PS1 e il percorso di uscita. Il programma verifica il rapporto e il sorgente dell'abbinamento Zubercal, le due tabelle PS1 e le ricevute. Le due riconciliazioni offline hanno prodotto gli stessi byte. [Rapporto di abbinamento precedente](../bkl046-ztf-zubercal-paired-photometry-20261207/riscontro-finale.json)
