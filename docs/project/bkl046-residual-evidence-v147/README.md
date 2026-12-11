# BKL-046 — Controllo del riferimento astrometrico WFC3 nella LMC

L'addendum v146 ha verificato che il servizio STScI attuale sposta effettivamente le coordinate quando si richiede un'epoca diversa dal 2016. Per controllare quale lista riproduca meglio i WCS archiviati, abbiamo misurato i centroidi nei FLC di `iabj02a6q` e `ifk901urq` con centroide 3×3 attorno al picco e finestra fissa 7×7. Le due liste condividono il cono e gli ID Gaia. I centroidi sono misurati una sola volta per sorgente e metodo a partire dal punto medio delle due previsioni sul rivelatore. Entrambi i metodi usano le stesse sorgenti qualificate. La scelta delle sorgenti e l'abbinamento usano il WCS archiviato. Il confronto usa centroidi misurati indipendentemente dal fit storico, ma le sorgenti del campione possono sovrapporsi a quelle usate dalla pipeline. [Addendum v146](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b52ef6d40401402cd435adc3d348ab5c7491c25d)

Il partizionamento è fissato per ID Gaia anche quando una sorgente ricorre su più immagini. Ogni modello affine usa soltanto l'insieme di addestramento e la stessa matrice di coordinate e lo stesso stimatore robusto. Le metriche sono calcolate sugli ID esclusi dal fit e le 458 occorrenze di verifica per metodo possono includere ID ripetuti tra esposizioni.

| Esposizione | Chip | Occorrenze di verifica | P90 7×7 affine Gaia 2016, px | P90 7×7 affine epoca osservata, px |
| --- | ---: | ---: | ---: | ---: |
| iabj02a6q | 1 | 199 | 0,122 | 0,548 |
| iabj02a6q | 2 | 205 | 0,108 | 0,591 |
| ifk901urq | 1 | 28 | 0,154 | 1,181 |
| ifk901urq | 2 | 26 | 0,102 | 0,691 |

Anche la proiezione senza fit affine e il metodo 3×3 favoriscono la lista 2016 in tutti e quattro i chip. Il coefficiente libero del trasporto, stimato sugli ID di addestramento, va da −0,044 a 0,086 nelle otto combinazioni. Le soglie di isolamento, qualità Gaia, DQ, SNR e accordo dei due metodi limitano il test a sorgenti centrabili nel cono comune. Il campione 2026 è il più piccolo.

Il risultato indica che le coordinate attuali propagate alle epoche nominali riproducono peggio il WCS archiviato di questi due FLC. La lista effettivamente passata al fit storico e la causa della differenza restano da verificare. Gli assi PSF/pixel restano aperti. Per il replay, `misura.py` usa i file fissati nell'addendum v146, i FLC e le librerie Astropy 7.2.0 e NumPy 2.3.5. Il rapporto conserva gli errori appaiati per sorgente e le esclusioni.
