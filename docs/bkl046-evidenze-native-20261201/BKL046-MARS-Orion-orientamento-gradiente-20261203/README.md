# BKL-046 · Direzione del gradiente di Orion sul cielo e sul rivelatore

Fit planare delle mediane già appaiate sulle stesse 8–9 sottotessere. Le direzioni sul cielo usano gli assi est e nord della griglia tangente, con il centro nominale di ogni sottotessera. Per SkyMapper il gradiente viene trasformato nei pixel nativi tramite le derivate locali del WCS di ogni FITS. Le variazioni sono distanze angolari circolari. Le coordinate del gradiente del rivelatore sono intese come assi dell'immagine, senza ricostruire il percorso elettronico di lettura.

| Confronto SkyMapper 2019 vs epoche precedenti | Rotazione WCS del rivelatore | Variazione della direzione sul cielo | Variazione della direzione nei pixel |
| --- | ---: | ---: | ---: |
| Centro, sui supporti appaiati | circa 179,8° | 1,8–13,0° | 166,8–178,5° |
| Tre zone periferiche | circa 179,8° | 1,3–5,4° | 174,7–178,5° |

Il gradiente SkyMapper resta orientato in modo simile sul cielo mentre ruota quasi di mezzo giro nei pixel. Nelle sottrazioni a colonne escluse, il caso centrale abbinato a [1,2] è meno stabile. Il fit ottenuto escludendo una colonna sposta la direzione 2019 fino a circa 275°. Il JSON conserva tutti gli angoli, i coefficienti, le derivate WCS e gli esiti per colonna.

Il risultato contrasta con un gradiente additivo fisso e di segno costante sugli stessi assi dei pixel. Il 2019 usa esposizioni da 5 s e CCD distinti. Restano compatibili effetti che variano con CCD, epoca, illuminazione o riduzione, oltre a strutture del cielo. Nei dati centrali confrontati sull'epoca comune da 100 s, i gradienti DECam e SkyMapper sono orientati quasi in senso opposto. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare la directory dei pacchetti Python, il volume delle analisi precedenti, l'archivio coordinatore BKL‑046 su H: e un nuovo JSON d'uscita.

