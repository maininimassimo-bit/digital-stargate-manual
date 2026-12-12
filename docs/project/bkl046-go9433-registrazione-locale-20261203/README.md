# BKL-046 · GO-9433 · Registrazione locale da controlli indipendenti dalle coppie

Il controllo riproduce la registrazione archiviata sulle sei pose lunghe e sui due chip ACS/WFC. Conserva la separazione originale fra stelle usate per la stima e stelle tenute in verifica. Esclude da entrambe le coorti tutte le componenti delle 11 coppie e qualunque controllo entro 12 pixel da un loro centro. Confronta la mediana delle traslazioni sul chip con la mediana delle 24 stelle di stima più vicine.

La registrazione locale migliora il P90 dell'errore radiale in 5 combinazioni posa–chip su 12 e lo peggiora nelle altre 7. Il P90 per combinazione va da 0,0822 a 0,1467 pixel con la mediana globale e da 0,0800 a 0,1493 pixel con la variante locale. Entrambi i modelli sono valutati sulle stesse stelle. La traslazione prevista per una coppia cambia al massimo di 0,0714 pixel nelle 66 previsioni, con l'ultimo vicino usato a distanze fino a 443 pixel.

La variante locale esaminata non giustifica di sostituire la registrazione globale nel protocollo del contrasto. Le previsioni sulle coppie non sono misure dirette dei loro centri, e nessun contrasto è stato usato per scegliere la traslazione. [Sensibilità del contrasto ai centri](../bkl046-go9433-contrasto-registrazione-20261203/README.md)

Riproduzione con verifica.py, radice H: dell'archivio coordinatore, dipendenze Python, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256. Nessuna esecuzione nativa o chiusura scientifica.
