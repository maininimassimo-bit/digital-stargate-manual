# Dipendenza del rumore correlato dalla geometria

Riprodurre integralmente v487 sulle due esposizioni GO9433 da 10 s e sul
riferimento indipendente A8 da 1 s. Richiedere identità byte per byte del
riscontro base. Conservare maschera comune, 25 regioni, trasformazioni, PAM,
ERR e sottrazione della mediana locale.

Per ciascun ricampionamento, suddividere le stesse regioni da 64 × 64 in
blocchi disgiunti a griglia fissa. Dimensioni altezza × larghezza da valutare
in pixel: 1 × 1, 1 × 4, 4 × 1, 2 × 2, 4 × 4, 8 × 8. Tenere solo i blocchi
interamente validi. Verificare che il caso 4 × 4 riproduca i blocchi originali
di v487 nello stesso ordine.

Misurare la MAD gaussiana del residuo di somma diviso per la deviazione
prevista con ERR diagonale e con aggregazione dei pesi di ogni pixel
riutilizzato, separando le esposizioni per la propagazione. Riportare il
fattore mediano di aumento previsto, il numero di blocchi e la distribuzione
per regione. Confrontare 1 × 4 e 4 × 1 sia sul campione completo di ciascuna
forma sia su celle comuni 4 × 4, usando le quattro strisce in ogni direzione.

Le geometrie selezionano supporti diversi. Le statistiche descrivono questa
coppia e la maschera fissata. Le regioni provengono dalle stesse esposizioni
e la sottrazione della mediana influenza le somme. Il protocollo non stima
una probabilità di copertura generale e non chiude un asse scientifico.
