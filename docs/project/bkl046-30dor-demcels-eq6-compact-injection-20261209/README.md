# BKL-046 — Risposta di Eq. 6 a sorgenti compatte in 30 Doradus

Sono state riprodotte due aperture di 3″ e 5″ selezionate in precedenza dalla copertura e centrate in posizioni diverse. Sono stati usati i dati DeMCELS delle tessere T08 e T09 e le due pose N673 disponibili, nei due scenari di smussamento già archiviati. Le 16 combinazioni condividono supporto e dati di partenza con il controllo riprodotto byte per byte.

La perturbazione è aggiunta dopo ricampionamento e smussamento, immediatamente prima della sottrazione del continuo. Una riga simulata entra solo in N662, con profilo gaussiano di FWHM 1,2″. Il continuo piatto simulato ha ampiezza doppia rispetto alla riga in ciascuna banda ed è normalizzato sull'intera griglia. Il confronto usa la risposta alla medesima riga in assenza del continuo simulato. La misura è il contrasto nell'apertura rispetto all'anello da 6″ a 8″, usando separatamente media e mediana. [DeMCELS, §4.3](https://arxiv.org/html/2409.04846v1)

| Perturbazione del continuo simulato | Apertura di 3″ | Apertura di 5″ |
| --- | ---: | ---: |
| Continuo piatto con profili coincidenti | 100,0% | 100,0% |
| r più intenso del 10% | 78,6% | 78,6% |
| r meno intenso del 10% | 121,4% | 121,4% |
| Profilo r da 1,5″ con pari integrale | 106,2% | da −37,3% a −29,5% |

Nell'apertura di 5″ i pixel validi trattengono soltanto il 18–19% della gaussiana di riferimento. Gli stessi pixel trattengono il 30–31% del profilo r allargato. La sottrazione può quindi invertire il segno del contrasto in una posizione con supporto incompleto. Nell'apertura di 3″ resta circa il 94% del profilo di riferimento. Le due posizioni riutilizzano gli stessi supporti nelle combinazioni per tessera e posa.

Si tratta di perturbazioni controllate in unità delle mappe su due posizioni. Le prove lasciano aperti la PSF reale, la risposta spettrale calibrata, l'efficienza del rilevatore e la validazione nativa. Nessuna chiusura scientifica è attribuita.

Riproduzione con `python -I -S -B misura.py RUNTIME_ASTROPY RUNTIME_SCIPY ARCHIVIO BASELINE_EQ6 OUTPUT.json`. Il programma verifica le impronte del driver e del riscontro originali e riproduce il riscontro prima di salvare il risultato. Due esecuzioni hanno prodotto lo stesso JSON.