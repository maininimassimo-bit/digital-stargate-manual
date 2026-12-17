# BKL-046 · Copertura M20 estesa a sei visite ZTF a 4″

Il controllo aggiunge le visite del 19 maggio e del 31 luglio 2018 al campione già congelato. Riapplica le maschere native, il minimo del 95% di peso del kernel e il limite del 5% sulle modalità sintetiche. Il confronto nativo a quattro visite viene riprodotto per intero. Restano le tre bande VPHAS+ e il minimo di 20 campioni appaiati per cella.

| Minimo visite | Quattro visite, pixel SHASSA | Sei visite, pixel SHASSA | Sei visite, stesse visite nella cella |
|---|---:|---:|---:|
| 1 | 239 | 248 | 242 |
| 2 | 207 | 221 | 214 |
| 3 | 180 | 203 | 192 |
| 4 | 147 | 184 | 173 |

Con almeno due visite valide per campione si ottengono 562 celle e 221 pixel SHASSA. Mancano ancora almeno 29 pixel al minimo. La migliore coppia fissa è 8 luglio e 31 luglio 2018 con 204 pixel. Il requisito di 250 non è raggiunto neppure con una sola visita per campione. Il risultato riguarda copertura e non misura la stabilità del segnale fotometrico o la validazione della risposta angolare diffusa.

Riproduzione con `python -I -S -B verifica.py <radice-fonti> <scratch> <FITS-VPHAS> <FITS-ZTF-nuovi> <maschere-ZTF-native> <rapporto-nuovo.json>`. I due avvii hanno prodotto SHA-256 17b330ac594b11d5b06dead166e888caa1954b899970471c8aedc77854dc43b5.