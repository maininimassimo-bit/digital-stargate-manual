# BKL-046 · Collaudo SCM e Qt in replica, v7

Il riesame della v6 ha rilevato che il dispatcher usava ancora il pin del worker precedente. La v7 lega l'ImagePath all'impronta del worker con telemetria presente nello staging v6. Avvio e recupero ricostruiscono lo stesso comando con il pin corretto. I vecchi esecutori rimangono disponibili per le rispettive repliche. Il controllo PlanOnly e la controprova del comando non avviano servizi e non cambiano R4.

La telemetria della replica contiene solo fase, verifica, evento e millisecondi monotoni. Le due verifiche per permesso, le scadenze e le condizioni del gate rimangono in vigore.