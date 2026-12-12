# BKL-046 · Trasformazione comune e colore RAW di M51

Per riportare la seconda e la terza posa nella geometria della prima, si stima una trasformazione comune da 29 stelle di calibrazione. Si confrontano similarità e affine con i centroidi locali usati nel precedente controllo. Per ogni posa si applica la trasformazione a ogni pixel dei ritagli. La combinazione bilineare delle tre pose e la fotometria usano sempre le stesse 29 stelle di verifica, con zero stimato sulle sole stelle di calibrazione. Il replay riproduce byte per byte il rapporto locale e verifica la trasformazione di un campo a gradiente noto.

| Registrazione | P90 astrometrico posa 2 / 3 (pixel) | P90 dell'errore B−R (mag) |
| --- | ---: | ---: |
| Centroidi locali | — | 0,0431 |
| Similarità comune | 0,620 / 0,903 | 0,0362 |
| Affine comune | 0,631 / 0,878 | 0,0381 |

Gli intervalli centrali al 90% delle differenze di P90 cromatico rispetto ai centroidi locali sono −0,0074 a +0,0021 mag per la similarità e −0,0099 a +0,0019 mag per l'affine. I confronti sono appaiati per stella. La prova mostra compatibilità cromatica per queste aperture e questi ritagli. I residui astrometrici restano sopra 0,30 pixel. Restano aperti la verifica della copertura sull'intera immagine, il collaudo nativo e la qualificazione astrometrica e cromatica su altri dati. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output`. Verifica il programma e il rapporto locali mediante SHA-256 e rilegge i tre RAW attraverso la catena già archiviata.
