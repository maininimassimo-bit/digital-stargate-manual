# BKL-046 — Trasferimento del confronto PSF a due campi DECam indipendenti

Si applicano la griglia estesa v320 e il fit sui pixel a scacchiera v319 a NGC 1291 e NGC 253, distinti dai campi usati per sviluppare il confronto. Il campione comprende tutte le 31 sorgenti Gaia del sottoinsieme fissato, ciascuna in tre visite. Tutti i 93 ritagli sono misurabili e nessun fit raggiunge il limite della griglia di centro o larghezza.

| Campo | Vittorie Moffat sull'intero cerchio | Vittorie Moffat nelle ali | SSE mediana nelle ali, gaussiana → Moffat |
| --- | ---: | ---: | ---: |
| NGC 1291 | 53/54 | 51/54 | 0,0555 → 0,0223 |
| NGC 253 | 39/39 | 38/39 | 0,1334 → 0,0550 |

La SSE è normalizzata al segnale osservato al quadrato sui pixel esclusi dal fit. Le visite riusano le stesse sorgenti e i pixel a scacchiera sono correlati. Le vittorie sono conteggi descrittivi. I metadati FITS generano avvisi su chiavi non standard, conservati come conteggi per visita. Nessuna estensione a PSF ellittiche o cromatiche e nessuna qualifica nativa. Entrambe le repliche sono identiche byte per byte.
