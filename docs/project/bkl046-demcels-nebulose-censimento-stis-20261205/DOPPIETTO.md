# Profili STIS nominali di Hα e [N II]

Si stima la posizione nominale di Hα dal massimo della posa lunga nei pressi di 6563–6576 Å. Si campionano poi le finestre del doppietto a −14,75 e +20,65 Å rispetto a quel massimo. Si confrontano tre larghezze di finestra su entrambe le pose e si mantengono sia la maschera DQ comune sia una variante che esclude picchi positivi nella posa breve. Questa seconda variante esclude i pixel oltre otto volte l'errore diagonale combinato e oltre il 15% della posa lunga in conteggi al secondo. L'esclusione usa lo stesso supporto per entrambe le pose.

| Sorgente | Rapporto dei conteggi [N II] / Hα | Cambiamento della larghezza RMS trasversale |
|---|---:|---:|
| SMP18 | La posa lunga dà 0,04–0,07. La posa breve non conferma il segnale. | Miscela a bassa affidabilità. |
| SMP19 | 0,45–0,49 nella variante con maschera dei picchi. | Aumento di circa 0,014–0,020″ entro 20 righe. |
| SMP30 | 3,18–3,52 nelle due pose. | Aumento di circa 0,016–0,036″ entro 20 righe. |

Per SMP19 il rapporto apparente nella posa breve passa da 1,03–1,05 a 0,49 con la maschera. La posa lunga resta a circa 0,45–0,46. Il rapporto 6584/6548 della posa breve resta inferiore a quello della lunga. Il test limita l'influenza dei picchi e conserva la discrepanza residua. Non prova da solo che tutti i picchi esclusi siano raggi cosmici.

Le misure sono conteggi al secondo su un asse nominale slitless, senza correzione di risposta spettrale o integrazione sul passabanda N662. Le larghezze sono momenti RMS del profilo trasversale dopo soglia a zero entro l'apertura indicata. Non sono FWHM del kernel DeMCELS. Queste evidenze mostrano che la miscela conta, specialmente per SMP30. Per misurarne l'effetto sul kernel serve ripetere il confronto con un profilo pesato sulla risposta N662.

Due esecuzioni hanno prodotto SHA-256 db4c0f011f32812df0969fd25ccc5e1c710a59a2e2eda38218ee11fcdb90fdbc.

    python -B misura-doppietto.py DIRECTORY_CENSIMENTO nuovo-riscontro.json

- [Profili e morfologia HST/STIS, Shaw et al.](https://archive.stsci.edu/hst/mcpn/papers/ApJ_V548p727.pdf)
- [Caratteristiche del filtro N662, Points et al.](https://arxiv.org/abs/2409.04846)
