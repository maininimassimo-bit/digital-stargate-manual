# BKL-046 · Registrazione astrometrica F814W

Il controllo mantiene le quattro pose FLC ACS/WFC, il catalogo Gaia DR3, i centroidi e la ripartizione spaziale delle stelle già usati nel confronto fotometrico. Confronta un modello affine a tre termini per coordinata con uno quadratico a sei termini. I coefficienti sono stimati sulle tessere di training. La misura P90 usa le stesse stelle escluse dal fit, con soglia immutata di 0,75 pixel. Il calcolo affine ha riprodotto il rapporto precedente su tutti gli otto chip-posa.

| Posa | Chip | P90 affine | P90 quadratico |
|---|---:|---:|---:|
| GO‑10775, 23 s | 1 | 0,9811 | 1,0195 |
| GO‑10775, 23 s | 2 | 1,0005 | 1,0201 |
| GO‑10775, 370 s | 1 | 1,0335 | 1,0549 |
| GO‑10775, 370 s | 2 | 1,1268 | 1,1254 |
| GO‑10922, 10 s | 1 | 0,3092 | 0,3156 |
| GO‑10922, 10 s | 2 | 0,7370 | 0,7306 |
| GO‑10922, 360 s | 1 | 0,3540 | 0,3617 |
| GO‑10922, 360 s | 2 | 0,7761 | 0,7821 |

Entrambi i modelli ammettono gli stessi tre chip-posa. Il quadratico lascia esclusi tutti i chip GO‑10775. La nostra riesecuzione ha riprodotto il JSON byte per byte.

Il catalogo [Griggio et al.](https://arxiv.org/html/2505.05604v1) usa entrambi i programmi, comprese le esposizioni F814W in esame nella Tabella 1. Si può usare come confronto diagnostico. L'indipendenza richiederebbe posizioni stimate da osservazioni che escludano le pose in prova. Il presente test conserva l'esclusione di GO‑10775 e non aggiunge misure fotometriche.
