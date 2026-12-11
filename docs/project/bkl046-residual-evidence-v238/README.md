# BKL-046 · centro PSF trasferito dalla posa appaiata di P330E

Per ciascuna delle otto pose P330E sul chip 1 ho trasferito, tramite i due WCS SCI, il centroide misurato nella posa appaiata. Ho imposto la stessa posizione ai modelli circolare ed ePSF e conservato i pixel di fit e di verifica del confronto precedente. Le posizioni trasferite differiscono dal riferimento WCS iniziale di 0,42–1,41 pixel.

| Banda | Rapporto ePSF/circolare, errore sui pixel, prima → con centro appaiato | Rapporto ePSF/circolare, errore sul flusso delle ali, prima → con centro appaiato |
| --- | ---: | ---: |
| F438W | 0,84 → 0,76 | 1,15 → 1,41 |
| F814W | 0,79 → 0,71 | 1,69 → 0,78 |

Le celle riportano la mediana dei due rapporti per visita. Con centro fisso dalla posa appaiata, entrambe le metriche migliorano nella visita ifi511 in entrambe le bande. Nella visita ifqj11 il flusso peggiora in entrambe, e in F438W peggiora anche L2. Il cambio di segno della mediana del flusso in F814W mostra che il giudizio dipende dal riferimento di posizione.

Il riferimento è indipendente dai pixel della posa in verifica, ma può condividere errori WCS e risente della maschera DQ della posa appaiata. I risultati valgono per queste due visite della stessa stella e non riabilitano la fotometria sul nucleo completo. Chiusura scientifica e prova nativa restano aperte.
