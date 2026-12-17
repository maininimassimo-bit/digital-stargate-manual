# BKL-046 — Covarianza del rumore su pose Hubble reali

Il confronto usa due pose distinte da 10 secondi, registrate sulla stessa griglia A8. Passano tutte le 25 regioni e si misurano 2.657 blocchi completi 4×4 sulla selezione comune. I blocchi appartengono alle stesse due esposizioni e non contano come altrettante acquisizioni indipendenti.

| Campionamento | Dispersione robusta con ERR diagonale | Dispersione con riuso dei pixel nativi | Correlazione a un pixel X / Y |
|---|---:|---:|---:|
| Pixel più vicino | 1,108 | 1,053 | 0,023 / 0,059 |
| Bilineare | 1,453 | 1,044 | 0,275 / 0,308 |

Con interpolazione bilineare, includere il riuso dei pixel nativi aumenta di un fattore mediano di 1,399 la previsione del rumore sui blocchi. La dispersione normalizzata residua si avvicina così a uno. La misura resta circoscritta a questi FITS, a questa maschera e a questa griglia. Il rendiconto v487 aggiorna l'asse del rumore correlato senza chiuderlo. Le elaborazioni da H e K coincidono byte per byte.
