# MUSE A826, collaudo del confronto fra cubo intero e finestra OH

Il lettore fissa le impronte dei due FITS, richiede la stessa griglia celeste e associa gli 11 centri spettrali consecutivi della finestra ad altrettanti piani interni del cubo intero, senza interpolazione. Confronta DATA, STAT e supporto finito dei cinque canali centrali. Registra la presenza della DQ e ne verifica l'uguaglianza se disponibile. Misura due contrasti OH sugli spaxel con DATA finito e STAT positiva nei tre canali usati dal contrasto.

Il cubo ESO ADP.2016-07-14T14-17-17.826 e il suo ritaglio storico sono stati riletti con impronte fissate. I cinque canali corrispondono agli indici da zero 1573–1577. Sono identici nei valori e nel supporto finito, con 90702–95467 spaxel DATA confrontabili per canale. I due contrasti hanno differenza zero. Gli artefatti storici non espongono un HDU DQ.

Il collaudo rileva un cambiamento di sette unità nel segnale, un valore di varianza alterato e la perdita di uno spaxel valido. Respinge uno spostamento della WCS spaziale, uno scostamento del centro spettrale, unità di varianza diverse e un'impronta difforme. Gli originali rimangono in sola lettura.

La prova positiva confronta lo stesso cubo storico con il suo ritaglio. Il confronto deve ancora essere applicato ai due cubi rigenerati dallo stesso input e con le rispettive ricevute. Il lettore confronta le uscite e non verifica da solo che i due run abbiano usato la stessa tabella ridotta. Nessuna equivalenza fra le due elaborazioni è attestata.
