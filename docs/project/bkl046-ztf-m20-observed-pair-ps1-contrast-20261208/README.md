# M20 · Flusso del membro debole e contrasto delle coppie rispetto a PS1

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Il riferimento è la fotometria r del catalogo PS1 per le stesse 29 coppie. Per ogni visita si stima uno zero additivo su 30–31 stelle isolate con identificativi disgiunti da quelli delle coppie. Le correzioni vanno da circa +0,14 a +0,25 mag. Il contrasto fra i membri è indipendente dallo zero scalare. Tre fit oscurati dalla maschera restano esclusi.

| Separazione | Coppie / misure utilizzabili | Scarto assoluto del membro debole dopo correzione, una → due sorgenti | Scarto assoluto del contrasto | Scarto assoluto del flusso totale con correzione |
| --- | ---: | ---: | ---: | ---: |
| 2–3″ | 7 / 70 | 0,552 → 0,125 mag | 0,095 mag | 0,070 mag |
| 3–4,5″ | 7 / 69 | 0,136 → 0,087 mag | 0,054 mag | 0,046 mag |
| 4,5–6″ | 15 / 148 | 0,212 → 0,041 mag | 0,057 mag | 0,054 mag |

Per ciascun valore si fa prima la mediana delle visite della stessa coppia e poi la mediana fra coppie. Dopo correzione lo scarto del membro debole migliora in 7/7, 6/7 e 13/15 coppie. Fra 4,5″ e 6″, usando lo zero originale lo scarto mediano passa invece da 0,080 a 0,167 mag. Sono quindi riportati sia lo zero dalle stelle isolate sia quello originale.

Sotto 3″ il fit con due sorgenti avvicina il membro debole al catalogo PS1, mentre il confronto precedente fra visite ZTF mostra una ripetibilità mediana peggiore. I flussi del catalogo possono risentire della sovrapposizione, delle passabande e dell'epoca. Il confronto non assegna al catalogo il ruolo di verità assoluta e lascia aperta la validazione della fotometria nelle scene affollate.

Riprodurre con verifica.py, rapporto delle coppie osservate, rapporto delle stelle isolate e un nuovo output. Due esecuzioni hanno prodotto byte identici. [Ripetibilità delle coppie osservate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/849dd189be546d13bf2bbc834e15e7f089066be7)
