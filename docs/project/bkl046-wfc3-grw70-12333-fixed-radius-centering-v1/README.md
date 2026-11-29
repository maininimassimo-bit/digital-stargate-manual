# BKL-046 · Sensibilità alla centratura dei colori a 5 pixel nel programma 12333

Ho spostato i 33 centroidi delle 11 triplette ammesse su una griglia da −0,50 a +0,50 pixel per asse, con passo 0,25. Mantengo l’apertura da 5 pixel, la PAM, il criterio DQ e il fondo mediano. Su 825 tentativi posa-offset, 791 conservano il supporto richiesto. Lo spostamento nullo riproduce le somme e tutti i 48 confronti di colore fra visite fissati nel rapporto precedente. [Rapporto a 5 pixel](../bkl046-wfc3-grw70-12333-fixed-radius-color-v1/README.md) · [Protocollo](protocollo.json)

Al centro nominale, dieci confronti superano tre volte la stima ERR più fondo per settori. Tre dei dieci restano sopra soglia per tutti gli offset comuni ammessi. Considerando gli estremi ottenibili con offset diversi per posa, nessuno dei dieci ha tutto l’intervallo fuori dalla soglia. Ogni confronto conserva almeno 13 offset comuni. [Riscontro](riscontro.json)

La griglia misura sensibilità deterministica, mentre la soglia di rumore resta quella del centro nominale. Gli estremi non rappresentano intervalli di confidenza. Il risultato riguarda il flusso a 5 pixel e mantiene aperto FILTER_COLOR/2.

