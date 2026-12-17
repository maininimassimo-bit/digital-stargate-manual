# BKL-046 — Verifica spaziale del colore strumentale di M51

Sono state rilette le 58 sorgenti comuni alle tre pose e ai due metodi.
Le identità Gaia sono disgiunte dalle coorti IC 1805 e M8–M20. Una
riproduzione del precedente split per hash restituisce esattamente il
P90 archiviato. Il nuovo confronto stima i parametri sulla prima posa e
usa zone opposte per stima e verifica, con gli stessi criteri per entrambi
i metodi. Le soglie 30, 90 e 180 arcsec mantengono le stesse sorgenti.
Le separazioni minime reali sono 293 arcsec per la divisione est–ovest e
438 arcsec per quella nord–sud.

Con il modello lineare il P90 bilineare è più basso in tutte le 18
combinazioni di due divisioni, tre pose e tre spostamenti di finestra.
Per le finestre nominali il delta va da −0,05162 a −0,01145 mag.
Con la sola correzione dello zero, alle finestre nominali il CFA diretto
prevale nelle prime due pose, la ricostruzione bilineare nella terza.
Due quadranti hanno rispettivamente 7 e 6 sorgenti di verifica, sotto
il minimo fissato a 8. Restano nel rapporto come casi insufficienti.

Le pose, gli spettri e le stelle di stima sono riusati nei confronti.
Il risultato misura il trasferimento spaziale entro una singola serie.
Le finestre rettangolari restano sintetiche. Non vengono stimate la
risposta assoluta della camera o l'incertezza su acquisizioni indipendenti.
Due esecuzioni hanno prodotto byte identici, senza avvii di PixInsight.
