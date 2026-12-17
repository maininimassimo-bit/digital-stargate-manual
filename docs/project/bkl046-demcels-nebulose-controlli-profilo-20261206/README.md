# BKL-046 — profili spaziali STIS di otto nebulose

Sono stati recuperati 22 FITS STIS e 31 ritagli DeMCELS per otto sorgenti già selezionate dall'incrocio dei cataloghi. Tutte le aperture STIS distano al massimo 5″ dalla rispettiva coordinata. Tutti i ritagli hanno il margine di almeno otto pixel richiesto in ingresso. Questo riscontro riguarda profili del rivelatore STIS. I ritagli DeMCELS sono stati verificati per copertura e rimangono disponibili per il confronto spaziale. [Registro STIS](https://archive.stsci.edu/hst/mcpn/obs_8271.html) · [DeMCELS DR1](https://datalab.noirlab.edu/data/demcels)

Sono state misurate 42 larghezze FWHM su tre finestre nominali attorno a Hα. Sei sorgenti hanno due pose con griglia e scala concordi, misurate con la stessa maschera DQ. Per ciascuna finestra il rapporto riporta la misura prima e dopo la sottrazione del continuo locale, stimato dalle bande 6530–6540 e 6600–6610 Å, oltre alla sottrazione del fondo spaziale.

| Sorgente | FWHM dopo il continuo | Massima differenza lunga/breve a finestra fissa |
|---|---:|---:|
| J-41 | 0,078–0,507″ | una posa |
| SMP16 | 0,864–1,073″ | una posa |
| SMP31 | 0,136–0,140″ | 0,002″ |
| SMP34 | 0,214–0,264″ | 0,047″ |
| SMP53 | 0,251–0,270″ | 0,010″ |
| SMP71 | 0,277–0,285″ | 0,002″ |
| SMP80 | 0,058–0,280″ | 0,201″ |
| SMP93 | 0,329–1,053″ | 0,540″ |

SMP80 e SMP93 mostrano le maggiori differenze tra pose. A SMP93 la scelta di sottrarre il continuo cambia la larghezza fino a 0,768″. J-41 è anch'essa sensibile al continuo e dispone di una posa sola. Questi casi restano nel rapporto e limitano l'uso del profilo come riferimento. Le differenze possono comprendere contributi della sorgente, del rapporto segnale/rumore e della calibrazione spettrale. La risposta strumentale bidimensionale e la PSF assoluta restano da qualificare.

I FITS originali con le impronte e i due rapporti identici sono su H:. Il rapporto delle misure ha SHA-256 41be087c70695309bc5abbb22d06c1325788260b1c5891d21d09a8bf199b1943. I programmi usano NumPy e Astropy. Gli ingressi di acquisisci.py e misura.py comprendono i verificatori già pubblicati del censimento STIS e le loro impronte. [Censimento e verificatori originali](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/22f9a674a330bd2cc3a3634eced8475fb9528ce0/docs/project/bkl046-demcels-nebulose-censimento-stis-20261205)
