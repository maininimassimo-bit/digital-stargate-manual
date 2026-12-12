# BKL-051 F06, correlazione locale e varianza di somme di pixel

Rilettura degli stessi 56 XISF storici in 28 coppie disgiunte. Nella differenza scalata si sottraggono le medie additive di riga e colonna e si riproduce la varianza residua del rapporto precedente. Per l'indipendenza si usa come riferimento un campo IID sottoposto alla stessa proiezione, che da sola induce correlazioni di segno noto. Per le somme di blocco si tiene conto del numero di blocchi, della regione rimasta dopo il ritaglio ai bordi e della sottrazione della media delle somme.

- In direzione orizzontale, a distanza di un pixel, la correlazione in eccesso è positiva in tutte le 28 coppie. Mediana +0,00376, intervallo osservato +0,00288 a +0,00443.
- In direzione orizzontale a distanze due e quattro pixel l'eccesso è negativo in tutte le coppie. Alla prima distanza verticale, l'intervallo attraversa zero.
- La varianza delle somme dei blocchi 2×2 supera il riferimento in entrambe le griglie verificate, da +0,16% a +0,66% sull'insieme dei risultati. Per i blocchi 16×16 le deviazioni descrittive, aggregate sulle due griglie, vanno da −2,13% a +2,70%. Cambiare origine della griglia modifica il fattore fino a 0,03087 sui blocchi 16×16.

Gli intervalli sono minimi e massimi osservati e non intervalli di confidenza. I pixel della stessa coppia e le due griglie sulla stessa immagine non sono repliche indipendenti. La struttura residua è rilevante quando il protocollo usa blocchi o un modello di incertezza sub-percentuale. Il test non distingue la causa fisica e non qualifica guadagno, esposizioni controllate o ammissione.
