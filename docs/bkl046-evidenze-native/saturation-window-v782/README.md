# BKL-046 — Supervisione grafica CAL-9560

Due repliche nella sessione Windows usano un testimone WinForms. Il supervisore lega comando, finestra, marcatore CAL-9560, acquisizione e chiusura ordinaria allo stesso handle originale. Il caso valido verifica l’uscita zero di quello stesso processo. I cinque casi negativi conservano lo stato di trattenuta e lasciano la chiusura al collaudo, fuori dal percorso di successo. I rapporti deterministici coincidono. Le catture, i log e le uscite sono archiviati su H: con impronte verificabili.

Il supervisore usa un registro e un sigillo numerico simulati, con l’impronta numerica verificata nel collaudo v781. Restano da qualificare la composizione con il canale firmato, il provider Qt effettivo, l’emittente di produzione e l’ammissione canonica.
