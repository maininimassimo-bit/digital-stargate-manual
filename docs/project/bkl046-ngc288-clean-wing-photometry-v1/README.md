# BKL-046 — Ripetibilità del flusso nelle ali pulite di NGC288

Le due pose brevi ACS/WFC F606W da 10 s riprendono le stesse 12 sorgenti con scia di saturazione nelle pose lunghe. Si usano la posizione del picco già registrata, la correzione PAM e gli offset interi. Il controllo confronta anelli circolari sui soli offset non flaggati in entrambe le pose. Richiede almeno il 97% di supporto per anello. Gli scarti sono percentuali simmetriche rispetto alla media delle due misure. Il fondo viene stimato in due anelli distinti.

| Anello di misura | Riferimenti utili | Entro 5% con fondo 16–22 px | Entro 5% con fondo 20–28 px | Entro 5% con entrambi |
|---|---:|---:|---:|---:|
| 3–6 px | 11 | 4 | 5 | 4 |
| 6–9 px | 9 | 2 | 1 | 1 |
| 9–12 px | 7 | 7 | 2 | 2 |
| 3–12 px | 8 | 3 | 2 | 2 |

Nell'anello 3–12 px con fondo 16–22 px gli scarti misurati vanno da −6,69% a +8,61%. La forte dipendenza dall'anello di fondo limita l'uso delle ali come riferimento fotometrico in questo campo. Le due pose hanno orientamento diverso e queste misure non modellano la variazione della PSF, la luce diffusa, l'affollamento o la covarianza. Nessun valore del nucleo flaggato entra nella misura. Il risultato non qualifica né il flusso totale né il recupero della scia. Nessuna esecuzione nativa o chiusura scientifica.

La replica legge i due FLC, le posizioni e le mappe PAM vincolate per SHA-256. [Selezione delle sorgenti](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/efff377443d42d6f20a203f0e89a77773dae4746/docs/project/bkl046-ngc288-saturated-trail-short-visit-support-v1)
