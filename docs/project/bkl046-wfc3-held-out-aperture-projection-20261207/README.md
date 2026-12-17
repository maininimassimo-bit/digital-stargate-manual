# BKL-046 — Trasferimento del termine di apertura a visite riservate

Per ciascuna visita di stima si calcola il vettore dei due contrasti passando da 5 a 10 pixel. Il vettore medio delle sole visite di stima viene applicato alle visite riservate. Per ogni variante si predice il differenziale quadratico a 10 pixel partendo dal risultato a 5 pixel e dal termine di proiezione calcolato con il vettore stimato. Il riferimento mantiene il valore a 5 pixel. Le divisioni per visita, stella e chip sono esplicite nel rapporto.

| Stima e verifica | Errore medio sul vettore senza correzione, mmag | Con correzione, mmag |
| --- | ---: | ---: |
| GD153 UVIS1 verso GRW70 UVIS1 | 3,74 | 3,80 |
| GRW70 UVIS1 verso GD153 UVIS1 | 3,95 | 3,66 |
| GRW70 UVIS1 verso GRW70 UVIS2 | 12,95 | 11,35 |
| GRW70 UVIS2 verso GRW70 UVIS1 | 3,74 | 11,02 |
| GRW70 UVIS2, una visita riservata alla volta | 12,95 | 7,23 |

Sul solo UVIS2 la correzione stima il segno del confronto nominale contro QE 002 in 6 visite su 6, contro 4 su 6 senza correzione. Nello stesso caso l'errore medio del differenziale quadratico sale da 220,07 a 258,02 mmag². Per la variante con entrambe le perturbazioni, l'errore medio scende da 259,02 a 105,11 mmag² e i segni corretti scendono da 6 a 5. Il segno e la precisione del differenziale sono quindi esiti da verificare separatamente.

Le ripartizioni riusano le stesse osservazioni. La differenza fra i chip è confusa con epoca e posizione. La misura qualifica il comportamento descrittivo di questa correzione sulle visite ammesse. Rimangono aperte l'estensione a nuovi standard, la prova nativa e la convalida scientifica della correzione.

Per riprodurre, passare a misura.py il rapporto della proiezione d'apertura, i rapporti di correzione per epoca nell'ordine GD153 e GRW70 e il percorso di uscita. I tre ingressi sono vincolati per SHA-256. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto della proiezione](../bkl046-wfc3-color-aperture-projection-20261207/riscontro.json)
