# BKL-046 — Trasferimento delle correzioni cromatiche da stelle standard a 47 Tucanae

La correzione è stimata dalle nove visite di GD153 e GRW+70°5824, con una mediana per chip, e applicata alle 23 sorgenti del campo di 47 Tucanae. Le 11 sorgenti UVIS1 e le 12 UVIS2 provengono da tre pose sugli stessi campi. Si misura la variazione di colore fra aperture da 5 e da 10 pixel. Per Omega Centauri il campione mantiene zero sorgenti ammesse.

| Chip | Colore | Nessuna correzione | Tabella del chip | Correzione dalle visite standard |
| --- | --- | ---: | ---: | ---: |
| UVIS1 | F438W − F606W | 7,56 | 8,34 | 8,43 |
| UVIS1 | F606W − F814W | 6,77 | 4,74 | 6,04 |
| UVIS1 | F438W − F814W | 12,86 | 12,02 | 13,51 |
| UVIS2 | F438W − F606W | 18,06 | 17,14 | 15,15 |
| UVIS2 | F606W − F814W | 4,93 | 27,43 | 13,95 |
| UVIS2 | F438W − F814W | 18,02 | 21,13 | 11,60 |

Valori espressi come errore assoluto mediano in millimagnitudini. Su UVIS2 la stima empirica migliora la mediana rispetto alla tabella per tutti e tre i colori, anche togliendo una visita standard alla volta. Su UVIS1 non si osserva lo stesso vantaggio. Per F606W − F814W su UVIS2 rimane migliore la mediana senza correzione. Per F438W − F814W sullo stesso chip, la stima empirica riduce la mediana rispetto alla correzione zero e ne aumenta il P90 da 46,48 a 69,31 millimagnitudini.

È una verifica di trasferimento su un campo distinto che condivide le pose fra le sorgenti. Le mediane e le esclusioni descrivono il campione e non stimano una validazione generale. Restano aperte la correzione per PSF con posizione e spettro variabili, la fotometria assoluta e la qualifica nativa PixInsight. Zero chiusure scientifiche.
