# M20 · Coppie PS1 osservate nelle dieci visite ZTF

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Il catalogo PS1 fissa posizione, separazione e contrasto prima di leggere i flussi ZTF. La selezione conserva 29 coppie fra 2″ e 6″ con differenza di magnitudine r fra 0,5 e 2. Sette non hanno altre sorgenti di catalogo entro 10″. Per le altre, le sorgenti vicine ammesse devono essere oltre tre magnitudini più deboli del membro più debole. Il confronto non aggiunge o modifica fotoni.

Il fit a una sorgente e quello a due sorgenti usano la stessa unione di supporti da 9×9 pixel e lo stesso fondo affine. I filtri di maschera, che ammettono i bit della precedente analisi stellare con valore combinato 2050, lasciano tre fit visita–sorgente esclusi. Le cinque coppie di visite forniscono 142 confronti su 145 pianificati.

| Separazione | Coppie di sorgenti | Confronti fra visite | Mediana dello scarto assoluto per coppia, una → due sorgenti | Coppie con scarto mediano ridotto |
| --- | ---: | ---: | ---: | ---: |
| 2–3″ | 7 | 35 | 0,0695 → 0,0776 mag | 3/7 |
| 3–4,5″ | 7 | 34 | 0,0431 → 0,0502 mag | 4/7 |
| 4,5–6″ | 15 | 73 | 0,0385 → 0,0327 mag | 9/15 |

La tabella calcola prima la mediana delle differenze assolute del membro più debole per ciascuna coppia di sorgenti. Fra le sette coppie senza altri vicini entro 10″, il fit con due sorgenti riduce lo scarto mediano in una delle tre coppie sotto 3″ e in tutte e quattro quelle più ampie. Il fit misura la ripetibilità a posizioni fissate. I flussi individuali di riferimento e la scoperta cieca restano da verificare. Le osservazioni condividono la geometria di un solo campo.

Riprodurre con verifica.py, i tre ingressi del banco originario delle visite ampie e un nuovo output. Due esecuzioni hanno prodotto byte identici. [Rapporto delle visite ampie ZTF](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/713318a17677cd6b246806976d26e1262297f4be/docs/project/bkl046-ztf-m20-recupero-irsa-alternativo-20261207/riscontro.json)
