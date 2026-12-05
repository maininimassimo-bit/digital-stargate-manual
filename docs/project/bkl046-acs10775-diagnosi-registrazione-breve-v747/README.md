# BKL-046 — ACS10775, perché mancano riferimenti brevi registrati

La prova rilegge i sei FLT, i cataloghi Gaia propagati alle date delle pose e il codice astrometrico fissato. I risultati dei dodici chip coincidono con il riscontro originale. Il contatore registra perché il centroiding respinge ciascuna finestra. Una seconda elaborazione diagnostica ignora solo DQ 4096 nella valutazione dei pixel del centroide. File, soglie, fit affine e tasselli di verifica restano invariati. [Protocollo](protocollo.json)

| Campo | Esito con i flag originali | Diagnostica che ignora solo il bit 4096 |
| --- | --- | --- |
| NGC4833 | La seconda posa supera la soglia su entrambi i chip. La prima ha zero ancore. | La prima posa ottiene ancore, ma il P90 sui tasselli esclusi sale a 4,67–4,97 pixel, contro un limite di 0,75. |
| NGC5139 | Nessuna delle due pose ha ancore sufficienti. | Tutti e quattro i chip restano con ancore insufficienti. |
| NGC6496 | Entrambe le pose superano la soglia su entrambi i chip. | Il controllo resta entro la soglia. |

In NGC4833 il flag 4096 compare al picco in 565 delle 720 finestre respinte per qualità del nucleo nella posa problematica. Ignorarlo recupera candidati per il fit, che non superano la verifica fuori campione. NGC6496 resta l'unico dei tre campi con due pose brevi registrate secondo il criterio originale. La registrazione è soltanto un prerequisito e non qualifica il flusso di una sorgente satura. Non si attribuisce il flag a una causa fisica, non si modifica alcun FLT e non si avvia PixInsight. [Riscontro per chip](riscontro.json)