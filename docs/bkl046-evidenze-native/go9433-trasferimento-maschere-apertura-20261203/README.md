# BKL-046 · Trasferimento delle aperture per nuclei saturi in NGC 104

Il calcolo rilegge il registro v762 su H:, legato all'impronta riportata anche nel [riepilogo v762](../acs-go9433-ngc104-v762/summary.json). Confronta le configurazioni di apertura e fondo per le 64 stelle con saturazione DQ 256 in entrambe le visite. La selezione usa il P90 dello scarto assoluto del rapporto tra posa lunga e corta normalizzato per durata, sullo stesso insieme di stelle. Si seleziona un'impostazione in una visita e si valuta nell'altra, in entrambe le direzioni.

| Configurazione di apertura | Stelle valide nella visita 01 | Visita 95 | Valide in entrambe |
| --- | ---: | ---: | ---: |
| Raggio 5, margine 1, anello 12–18 | 64 | 64 | 64 |
| Raggio 5, margine 1, anello 15–21 | 64 | 64 | 64 |
| Raggio 6, margine 2, anello 12–18 | 55 | 44 | 36 |
| Raggio 7, margine 3, anello 15–21 | 46 | 37 | 25 |

Fra le configurazioni che mantengono almeno il 90% della coorte, l'apertura originale viene selezionata in entrambe le direzioni. Il P90 rimane 1,72% e 1,78% nelle rispettive visite. Le aperture più ampie riducono la copertura e i confronti sui soli casi validi sono riportati separatamente. La coorte è la stessa nelle due visite e non include scie di sei pixel o più. Restano aperte la generalizzazione a scie estese, la fotometria assoluta e la riproduzione nativa.

Per riprodurre, passare al verificatore flux-ledger.json v762 dall'archivio fisico e un nuovo percorso di rapporto.
