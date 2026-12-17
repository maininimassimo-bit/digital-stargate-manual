# BKL-046 · Maschere stellari fisse su VPHAS+ Hα/r/i

Il controllo usa il catalogo r della stessa sequenza. Sono mascherate le sorgenti con classificazione stellare −1 o −2 fino a r=19,5. Ai picchi da almeno l'80% della saturazione si applica un raggio fisso di 8″. Le altre maschere usano raggi di 1″, 2″ e 4″. Le maschere sono comuni alle bande e vengono applicate prima delle medie. Si mantiene il requisito di 20 campioni appaiati su 25 per cella.

| Raggio | Campioni esclusi | Celle ZTF mantenute | Pixel SHASSA mantenuti |
| --- | ---: | ---: | ---: |
| 1″ | 2 | 1.040 | 323 |
| 2″ | 77 | 1.025 | 323 |
| 4″ | 2.745 | 645 | 268 |

Per ciascun raggio il controllo senza maschera usa esattamente le celle mantenute dalla maschera, ricostruite con tutti i campioni prima della nuova esclusione. Con 4″ e il modello con r e i, la correlazione NB_659–ZTF r cambia da −0,011 a 0,042 nell'apertura centrale larga e da 0,039 a 0,056 in quella periferica. La relazione NB_659–SHASSA Hα passa rispettivamente da 0,128 a 0,170 e da 0,426 a 0,417. L'attenuazione della relazione NB_659–ZTF r dopo il controllo r/i persiste con la maschera sui campioni osservati.

Il controllo copre le sorgenti catalogate selezionate e non verifica la rimozione completa degli aloni o delle sorgenti sotto soglia. La perdita di copertura a 4″ è riportata separatamente dagli effetti del mascheramento sulle celle comuni. La calibrazione del continuo diffuso resta aperta. Due esecuzioni hanno prodotto byte identici.

Per riprodurre usare `python -I -S -B maschera.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Confronto sulle tre pose VPHAS+](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3337a6005850d4436f0aac14e6d0865c57650b7b)
- [Controllo dei cataloghi VPHAS+](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/53ecd3a39411c04bcd36258d63b98df4588ec3eb)
