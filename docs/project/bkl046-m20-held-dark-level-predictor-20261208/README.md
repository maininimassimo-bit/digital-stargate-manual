# BKL-046 · Livello scuro e contrasto M20 fuori campione

Il confronto riusa i due terzetti M20 già congelati e il supporto comune originale. Per ciascun quadrante escluso confronta i minimi quadrati con sola costante, posizione est–nord, livello scuro e posizione più livello scuro. Il centraggio e la scala del predittore scuro provengono dai tre quadranti di addestramento. Per il contrasto luminoso si usa il riferimento scuro pesato del terzetto. Per il drift si usa il controllo scuro precedente.

| Terzetto e contrasto | Posizione, errore mediano per quadrante | Posizione + fondo scuro | Quadranti migliorati |
| --- | ---: | ---: | ---: |
| 2024, luminoso meno riferimento | 12,83 DN | 13,06 DN | 0/4 |
| 2026, luminoso meno riferimento | 11,36 DN | 11,82 DN | 2/4 |
| 2024, drift scuro | 12,07 DN | 11,56 DN | 2/4 |
| 2026, drift scuro | 10,19 DN | 9,64 DN | 4/4 |

I valori aggregano le mediane degli errori assoluti dei singoli quadranti. In entrambi i terzetti il livello scuro aggiunto alla posizione aumenta l'errore mediano del contrasto luminoso, mentre riduce quello del drift. Il coefficiente del livello scuro risulta negativo in tutti i fit con il piano. I valori dello scuro sono presenti sia nel predittore sia nel contrasto sottratto. Un errore condiviso può alterare la relazione, che non misura il guadagno del sensore né separa cause additive e moltiplicative. La verifica riguarda 1.786 e 1.582 punti condivisi rispettivamente nei due terzetti, con due unità temporali e un solo campo.

L'archivio include le dodici immagini e maschere originali, i piani e i lettori fissati per hash. Ripetere con il runtime scientifico della VM.

    python -I -S -B misura.py . replica.json

Nessuna esecuzione PixInsight o chiusura scientifica. [Controllo per quadranti](../bkl046-m20-held-background-quadrants-20261208/README.md)
