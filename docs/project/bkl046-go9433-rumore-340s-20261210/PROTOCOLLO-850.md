# Secondo tentativo con un'area astrometrica più ampia

Il primo tentativo si è fermato prima di stimare qualunque traslazione.
Il margine di 500 px lasciava 17 e 13 controlli per la stima,
rispettivamente, a fronte di 20 richiesti. Il raggio massimo passa a
850 px e resta identico per entrambe le immagini. Il raggio minimo,
il partizionamento per indice, i criteri per scartare i centroidi e
tutte le soglie del primo protocollo restano applicati. Conservare
anche i riscontri originali del tentativo a 500 px.

Riportare inoltre il p90 nei controlli esclusi entro 500 px, usando la
traslazione stimata fino a 850 px. Richiedere almeno dieci controlli
locali esclusi e p90 locale non superiore a 0,75 px. Considerare i
filtri di prossimità alle stelle e il supporto DQ del protocollo
originale per tutte le misure di rumore.
