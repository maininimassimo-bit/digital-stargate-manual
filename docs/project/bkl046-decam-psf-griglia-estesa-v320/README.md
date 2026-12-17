# BKL-046 — Sensibilità del confronto PSF alla griglia di ricerca

Si riusano i 24 ritagli S12, le stesse partizioni dei pixel e il fondo di v319. La griglia estesa contiene tutti i candidati originali e porta gli spostamenti di centro fino a 1,875 px per asse e le larghezze FWHM da 0,75 a 8 px. Il valore beta Moffat resta quello della griglia originale.

| Campo | Fit parziali al limite, gaussiana | Fit parziali al limite, Moffat | Moffat migliore nelle ali |
| --- | ---: | ---: | ---: |
| M83 | 18 → 2 su 24 | 17 → 3 su 24 | 10/12 in entrambe le griglie |
| NGC 1365 | 24 → 0 su 24 | 24 → 0 su 24 | 12/12 in entrambe le griglie |

In NGC 1365 nessun punteggio sui pixel esclusi cambia. In M83 nessun ritaglio migliora sul cerchio intero con la griglia estesa, per nessuno dei due modelli. Il punteggio mediano sull'intero cerchio sale da 0,468 a 0,477 per gaussiana e da 0,472 a 0,479 per Moffat. Il vantaggio nelle ali rimane circoscritto alle stelle osservate. Il test di sensibilità non fornisce centri o larghezze di riferimento indipendenti. Replica identica byte per byte.
