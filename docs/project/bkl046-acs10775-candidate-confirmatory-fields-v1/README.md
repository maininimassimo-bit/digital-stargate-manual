# BKL-046 — Esposizioni ACS10775 F606W per una verifica su campi indipendenti

L'inventario MAST espande le associazioni in prodotti individuali. Le liste dei prodotti e i primi 65.536 byte dei dieci FLC sono vincolati per SHA-256. Gli header confermano ACS/WFC pieno fotogramma, gain 2 e F606W nel programma 10775.

| Campo | Posa breve | Pose più lunghe | Intervallo fra le acquisizioni |
|---|---:|---:|---:|
| NGC6397 | 1 × 1 s | 4 × 15 s | 86,8 min |
| NGC7078 (M15) | 1 × 15 s | 4 × 130 s | 91,85 min |

Ciascun campo ha una sola immagine alla durata minima nella rispettiva serie. L'associazione con pose di altri programmi non è stabilita. Le pose lunghe possono alimentare un controllo della ripetibilità della saturazione se ciascuna mostra lo stesso oggetto e se i pixel lo consentono. Per usare la posa breve come guida e verificare il risultato serve anche una misura separata della sorgente. L'inventario non misura DQ, copertura effettiva, saturazione, affollamento o recupero del flusso. Nessuna esecuzione nativa o chiusura scientifica.

La replica offline con Astropy usa le risposte MAST e gli header fissati nella custodia H:. [Catalogo MAST](https://mast.stsci.edu/) · [Studio HSTPROMO sui campi](https://doi.org/10.1088/0004-637X/797/2/115)
