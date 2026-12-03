# BKL-046 · Profili stellari rossi e blu in M51 e nel Tripletto

Si misurano i momenti dei profili sulle griglie di parità bilineari, in aperture da 6 pixel centrate sulle posizioni verdi già verificate. Il fondo è la mediana dell'anello 9–13 pixel. Si conservano i campioni con segno e si escludono aperture con contributori al limite del decoder, flusso insufficiente o matrice dei momenti non ammissibile. I controlli sintetici verificano il centro e la larghezza relativa di profili simmetrici e rifiutano un'apertura priva di segnale.

| Campo | Stelle comuni | Mediane appaiate della larghezza blu meno rosso (pixel) | P90 della distanza fra i centroidi (pixel) |
| --- | ---: | ---: | ---: |
| M51 | 58 | −0,001 / +0,012 / +0,009 | 0,169 / 0,255 / 0,324 |
| Tripletto | 50 | +0,016 / 0,000 / +0,016 | 0,405 / 0,401 / 0,435 |

La larghezza è il raggio quadratico medio del profilo entro l'apertura. Le differenze mediane di larghezza sono piccole in questo estimatore. La separazione dei centroidi è più marcata nel Tripletto. La misura include ricostruzione e finestra di fotometria. Restano da verificare la PSF prima della ricostruzione e il contributo di questi spostamenti allo scarto cromatico. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e riproduce byte per byte i rapporti di fotometria a raggio 6 dei due campi.
