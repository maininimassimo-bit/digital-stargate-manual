# Transazione di recupero MARS

Il modulo implementa il marker esclusivo nel percorso storico del probe e collega la ricevuta terminale alla nuova identità, al boot, al processo osservato e al risultato. Richiede un chiamante che detenga il lock di transizione, verifichi lo stato R4 e fornisca le primitive protette di lettura e scrittura. Il descrittore offline v486 non autorizza chiamate SCM.

Il collaudo usa due processi reali in contesa per la creazione esclusiva su un volume locale. Simula l'avvio e il supervisore. Un arresto prima del marker lascia aperta la possibilità di riesame. Un arresto dopo il marker impedisce la ripetizione automatica. Anche un risultato legato a un PID diverso blocca la pubblicazione terminale.

L'adattatore di produzione deve mantenere la custodia R4 al momento dei controlli, rilasciarla durante la sonda per permettere misure di accesso attendibili, e verificarla dopo la sonda. Va aggiornato anche il lettore della ricevuta. Servono ancora i collaudi integrati e le revisioni ARB e RQ.