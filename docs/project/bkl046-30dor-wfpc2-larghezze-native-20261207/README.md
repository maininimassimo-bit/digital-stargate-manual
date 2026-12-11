# BKL-046 — Larghezze dei nuclei WFPC2 a 30 Doradus

Le due pose WFPC2 F656N della visita 8163 sono state rilette dai FITS archiviati. La replica del rapporto di copertura è identica. Al centro MUSE (224,288), tutti i campioni WFPC2 condivisi fra le pose e ammessi dalla maschera Gaia provengono dal chip 1. Sono 365 nel raggio di 3″, 1.117 nel raggio di 5″ e 1.151 nell'anello.

| Posa | Nuclei locali accettati sul chip 1 dopo propagazione Gaia | FWHM mediana | P90 FWHM |
| --- | ---: | ---: | ---: |
| u5bd0305r | 4 | 0,07093″ | 0,10848″ |
| u5bd0306m | 3 | 0,08742″ | 0,10899″ |

Tre stelle sono accettate in entrambe le pose dopo la propagazione dei moti propri. Il P90 della differenza assoluta di FWHM fra pose è 0,01933″. Le soluzioni WCS divergenti sono state escluse dalla misura e i rifiuti sono contati per chip. Il fit misura il nucleo circolare. Le ali e la forma della PSF restano aperte.

Nel centro (224,288) si sostituiscono le larghezze nulle del test precedente con quelle misurate sul chip 1. Per le 64 combinazioni con convoluzione, le frazioni di supporto in apertura e anello coincidono con il test precedente. Il massimo supporto minimo resta 41,34% a 1,301″ e 40,85% a 1,380″. Nessun caso supera il 50% di copertura comune con i tre strumenti. Il test usa ancora la larghezza N662 come approssimazione per il prodotto DeMCELS sottratto di continuo.

Due esecuzioni di ciascun passaggio hanno prodotto risultati identici. Eseguire prima misura.py e poi verifica-copertura.py con le directory Astropy/NumPy e SciPy, la radice dell'archivio coordinatore e un nuovo percorso JSON di uscita. Il secondo script richiama il banco delle larghezze precedente mediante impronte fissate.