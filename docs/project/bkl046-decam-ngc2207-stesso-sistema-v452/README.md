# BKL-046 — Correzioni a parità di sistema fotometrico su NGC2207

Per sei notti e quattro CCD, sono state confrontate le stesse 303 stelle con spettri Gaia XP. La magnitudine osservata SkyMapper è stata riportata nel sistema DECam con la differenza sintetica per stella fra DECam e la banda SkyMapper DR4 digitalizzata in v451. Questo passaggio usa le bande e lo spettro, senza stimare parametri dai dati DECam. Gli offset fotometrici sono stati poi stimati separatamente ogni notte dai soli tre CCD donatori e applicati al quarto. Il confronto storico è stato replicato sugli stessi dati e verificato contro v449.

| Correzione | SkyMapper osservato | SkyMapper trasferito in DECam | Gaia XP sintetico DECam |
| --- | ---: | ---: | ---: |
| Solo g, stimata su SkyMapper osservato | 24/24 | 0/24 | 0/24 |
| Solo g, stimata su SkyMapper trasferito | 8/24 | 12/24 | 16/24 |
| g e r, stimate su SkyMapper trasferito | 0/24 | 17/24 | 18/24 |

La tabella usa la risposta DECam di riferimento, comprensiva di atmosfera. Conta i casi in cui migliorano gli RMS di g e g−r e, per la correzione a due bande, anche di r. Nel caso a una banda l'RMS di r deve essere invariato. Contro Gaia XP, la correzione trasferita a due bande riduce gli RMS di r e g−r in 24/24, mentre g migliora in 18/24. Con le perturbazioni di digitalizzazione di v451, i successi simultanei della correzione a due bande variano fra 13/24 e 19/24 contro SkyMapper trasferito e fra 13/24 e 18/24 contro Gaia XP. Il rapporto include la variante DECam senza atmosfera e i risultati per notte e CCD.

La correzione storica in g dipende dal sistema di riferimento. La trasformazione riduce il disaccordo fra i confronti ma non basta per adottare un offset universale. Il trasferimento e il riferimento Gaia condividono gli spettri XP, che contribuiscono anche ai punti zero DR4. Questo è un confronto descrittivo su un campo riutilizzato. La convalida su un campo e un riferimento indipendenti e la prova nativa restano aperte. [Pubblicazione SkyMapper DR4](https://doi.org/10.1017/pasa.2024.53)

