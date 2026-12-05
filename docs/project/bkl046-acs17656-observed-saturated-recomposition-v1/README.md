# BKL-046 — Ricomposizione di una scia di saturazione realmente acquisita

ACS/WFC F606W, programma 17656, chip 1, gain 2. Le pose jfdp02vfq e jfdp02vdq da 150 s mostrano una componente con 11 pixel DQ 256. A turno jfdp02vwq e jfdp02w3q, entrambe da 40 s, fungono da guida e riferimento di verifica. Il protocollo usa i centri interi archiviati, la correzione PAM, la divisione per il tempo e il fondo mediano su un anello comune.

La transizione a coseno usa la distanza dalla componente satura. Il raccordo netto sostituisce soltanto quella componente. Lo stesso supporto di misura è applicato ai metodi confrontati. La primaria usa 316 pixel su 317. La replica ne usa 303 e resta sotto la soglia del 97%.

| Posa | Metodo | Scarto di flusso nei due scambi guida/riferimento |
|---|---|---:|
| Primaria | Valori registrati | +2,65% a +3,48% |
| Primaria | Raccordo netto | −17,19% a −10,49% |
| Primaria | Raccordo 2 px | −13,45% a −8,64% |
| Primaria | Raccordo 3 px | −8,69% a −5,97% |
| Replica diagnostica | Raccordo 3 px | −8,79% a −6,06% |

Il raccordo da 3 px riduce l'errore al bordo, ma in entrambe le configurazioni della primaria lo scarto di flusso supera il 5%. Il confronto non isola i contributi della risposta del CCD, dello spostamento residuo e della PSF. Le configurazioni si scambiano gli stessi riferimenti e non rappresentano repliche stellari indipendenti. Nessuna esecuzione nativa o chiusura scientifica.

[Misura della scia](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/83da4269ab90b9c66632d932c523339e1b253405/docs/project/bkl046-acs-17656-gain2-saturation-trails-v1)
