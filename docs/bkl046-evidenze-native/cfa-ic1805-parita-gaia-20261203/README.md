# BKL-046 · IC 1805, controllo G1/G2 con riferimento Gaia

Il programma unisce i due riscontri congelati per posa e stella. Tutte le 1.123 associazioni Gaia appartengono alle 2.003 con misure G1/G2. Il taglio G1/G2 già usato a 0,30 pixel conserva 630 associazioni (56,1%) sulle 38 pose e 42 stelle del campione Gaia. Le 880 associazioni prive di riscontro Gaia restano fuori da questa misura.

| Residuo, P90 in pixel nativi | Insieme Gaia | G1/G2 entro 0,30 px | G1/G2 sopra 0,30 px |
| --- | ---: | ---: | ---: |
| Contro Gaia per posa | 0,322 | 0,262 | 0,414 |
| Differenziale Gaia | 0,380 | 0,273 | 0,479 |
| Diretto sul rivelatore | 0,380 | 0,268 | 0,476 |

Per il residuo differenziale, le pose con P90 entro 0,30 passano da 6 a 32 su 38 dopo il taglio, con almeno dieci associazioni selezionate in ogni posa. Togliendo a turno una stella, il vantaggio P90 del gruppo selezionato rispetto al gruppo complementare resta fra 0,185 e 0,218 px. Togliendo una posa varia fra 0,202 e 0,215 px. Le due letture coincidono byte per byte.

La selezione mostra un’associazione con residui minori anche usando Gaia. I due riscontri condividono centroidi e pose, e il taglio esclude il 43,9% del sottoinsieme Gaia. Il risultato vale per le associazioni trattenute. Restano da verificare la copertura fotometrica che ne deriva, la PSF, il confronto fra kernel e il trasferimento su pose indipendenti. Nessuna prova nativa è stata avviata.

Per riprodurre usare verifica.py con i rapporti congelati BKL046-CFA-IC1805-parita-verdi-v1 e BKL046-CFA-IC1805-Gaia-registrazione-v1, nel loro ordine, e un percorso di output assente.
