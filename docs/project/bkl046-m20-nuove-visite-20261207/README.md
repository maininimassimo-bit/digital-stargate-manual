# BKL-046 · Due visite ZTF indipendenti sul campo M20

Sono stati acquisiti due ritagli ZTF r, campo 282, CCD 08 Q1, del 19 maggio e del 31 luglio 2018. I due ritagli coprono geometricamente tutte le 1.576 celle candidate. Con immagine nativa finita e maschera zero in almeno 20 dei 25 campioni risultano valide 1.486 celle per il 19 maggio e 1.576 per il 31 luglio. Si confrontano i pixel alla stessa posizione del ritaglio da 360″ già archiviato. Per ciascuna visita coincidono esattamente tutti i 126.736 pixel sovrapposti. La mappa dei pixel interi del ritaglio coincide con la WCS della maschera completa sui 25 punti di controllo.

Sono misurate tutte le 111 stelle del controllo precedente. La mediana della larghezza equivalente ricavata dai secondi momenti troncati è 2,814″ il 19 maggio e 2,624″ il 31 luglio. Si può quindi verificare con questi ingressi il candidato a 4″. Il numero di celle e pixel SHASSA comuni alla serie estesa dopo convoluzione e selezione delle visite resta da misurare.

Due esecuzioni hanno prodotto SHA-256 f72c7a5164529322deca6b0bbcc269e1945d96d49bce4c1c5f12c7efff23c8a1. Gli URL e le impronte delle singole immagini e maschere sono nel riscontro. Lo ZIP H/K contiene i due nuovi FITS. Le maschere e i ritagli precedenti restano nell'acquisizione originale indicata nel manifest.

Riproduzione con `python -I -S -B verifica.py <radice-fonti> <scratch> <cartella-FITS-nuovi> <cartella-acquisizione-originale> <riscontro-nuovo.json>`.

- [API dei ritagli ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)