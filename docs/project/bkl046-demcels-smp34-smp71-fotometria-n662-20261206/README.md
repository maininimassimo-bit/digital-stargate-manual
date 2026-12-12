# BKL-046 — fotometria N662 su SMP34 e SMP71

Nei CCD nativi, il confronto usa aperture di 1,5″, 2,5″ e 3,5″, fondo da un anello fra 5″ e 7″ e una scala relativa calcolata con stelle Gaia. Le pose con saturazione o bleeding nell'area di controllo sono conservate ed escluse dal confronto. Per 2,5″ si controlla conservativamente tutta l'apertura fino a 3,5″. Stelle distinte sono riservate alla verifica del fattore di scala. [Maschere e CCD controllati](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1508e15a773361b7abfa5907a7faafa380283cd8)

| Sorgente | Apertura | Pose brevi/lunghe utilizzabili | Mediana lunga rispetto alla breve | Escursione pose brevi | Escursione pose lunghe |
|---|---:|---:|---:|---:|---:|
| SMP34 | 1,5″ | 3 / 5 | −11,49% | 8,49% | 17,58% |
| SMP34 | 2,5″ | 3 / 5 | −0,99% | 6,70% | 18,03% |
| SMP34 | 3,5″ | 3 / 5 | −1,46% | 8,58% | 22,89% |
| SMP71 | 2,5″ | 3 / 1 | −3,31% | 6,57% | una sola posa |

Per SMP34 il catalogo iniziale era troppo ristretto per calibrare le pose. Il secondo passaggio usa un cono Gaia di raggio 0,10° e limita i candidati alla geometria del CCD di riferimento prima di misurarli. I residui assoluti delle stelle riservate hanno mediana 5,49% e massimo 21,02%. L'accordo tra le mediane a 2,5″ va letto insieme all'escursione delle cinque lunghe. Per SMP71 i residui riservati hanno mediana 5,19% e massimo 32,70%. L'unica posa lunga utilizzabile impedisce di stimare la ripetibilità delle lunghe. [Catalogo Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

Le misure sono relative al primo CCD breve per sorgente. Le escursioni riguardano il campione misurato e non definiscono intervalli di confidenza. Il rapporto conserva fallimenti e aperture escluse. I FITS e i dati Gaia rimangono su H:. Le repliche delle misure coincidono per SHA-256. I due riepiloghi hanno rispettivamente SHA-256 0cf4dad39a364d1d20485c132073d99d7b3070cb5fb28db819dbc740187c19cf e 29c5225dc4e3dbd93afd058c33a06408efb3da9dad44f66753d7cba65159a83a.
