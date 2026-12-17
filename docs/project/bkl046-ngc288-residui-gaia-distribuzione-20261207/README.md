# BKL-046 · Distribuzione dei residui Gaia sulle guide NGC 288

La prova riproduce il fit Gaia con WCS d’archivio e 1.327 corrispondenze nei tasselli riservati delle due guide, su quattro combinazioni posa e chip. Il P90 della distanza individuale è 0,363–0,410 px. In totale 332 corrispondenze superano 0,25 px e 71 superano 0,50 px.

Il P90 delle norme dei vettori mediani di tassello varia da 0,098 a 0,138 px per combinazione. Queste mediane usano 83 tasselli con almeno otto corrispondenze. Altri 48 tasselli con corrispondenze sono sotto soglia. Lo scarto individuale include gli errori di misura del centroide e il fit residuo. I vettori mediani descrivono lo scostamento coerente locale nel campione. Il rapporto conserva otto vettori misurati per combinazione, rappresentativi del P90 radiale nei rispettivi settori, per estendere le prove di sensibilità. I vettori non sono limiti di confidenza per la posizione dei nuclei saturi.

Eseguire `verifica.py` con la radice dei pacchetti ACS, `protocollo.json` e un nuovo rapporto. Gli ingressi dell’astrometria sono fissati per SHA-256. Le due repliche sono identiche.