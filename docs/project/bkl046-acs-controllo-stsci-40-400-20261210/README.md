# BKL-046 — Controllo indipendente STScI a 40 e 400 secondi

| Posizione sul rivelatore lungo | Solo disco | Disco e scia, DQ esattamente 256 | Con traslazione WCS del ritaglio breve |
|---|---:|---:|---:|
| 1711, 225 | 4,338 | 9,328 | 9,314 |
| 1205, 238 | 9,184 | 9,966 | 9,974 |
| 3159, 312 | 3,283 | 9,091 | 9,077 |

Il rapporto atteso dalla sola durata è 10. Usare il bit 256 anziché l'uguaglianza esatta cambia il risultato solo nella terza regione, da 9,091 a 9,094. I WCS prevedono spostamenti di 0,93–1,12 pixel e la sensibilità alla traslazione intera è piccola rispetto alla sensibilità alla maschera. Entrambe le esposizioni riportano lo stesso riferimento flat, guadagno 2 e correzione CTE completata.

Il controllo è indipendente dai dati GO9433. Per la riproduzione è stata usata la PAM d'archivio congelata nello studio, mentre il notebook genera PAM dai FITS. La posa da 40 secondi contiene da 2 a 33 pixel saturi nelle tre aperture. Anche il caso più luminoso, con circa 94.500 elettroni al secondo nell'apertura breve, rimane quindi un confronto tra due esposizioni con saturazione locale. I risultati H e K coincidono byte per byte.

Le coordinate delle tre sorgenti e la coppia di file FLC provengono dal tutorial di STScI. I FITS completi sono archiviati su H e K. [Esempio STScI sulla linearità delle sorgenti sature](https://spacetelescope.github.io/hst_notebooks/notebooks/ACS/acs_saturation_trails/acs_saturation_trails.html)
