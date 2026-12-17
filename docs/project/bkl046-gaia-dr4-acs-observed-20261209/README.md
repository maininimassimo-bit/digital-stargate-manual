# BKL-046 | Spettri Gaia DR4 osservati nel confronto ACS

I coefficienti osservati di GD71 e GD153 provengono dal repository ESA Gaia DR4. La selezione HEALPix ha individuato due partizioni VOParquet. Entrambi i file coincidono con i checksum MD5 ESA. L'estrazione richiede esattamente una riga per ciascun identificatore e conserva SHA-256, ETag e percorso delle partizioni. [Archivio Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_archive/sec_cu9arch_changes_compared_with_previous_version/ssec_cu9arch_bulk_download.html) · [Tabella dei coefficienti](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_spectroscopy/ssec_dm_xp_continuous_mean_spectrum.html)

Gli spettri sono stati calibrati con GaiaXPy 3.0.0, correzione di ingresso attiva, griglia 336–1020 nm a passo 2 nm. Il confronto usa le stesse dodici pose ACS del controllo simulato, due per filtro e per sorgente, e riproduce byte per byte il confronto ACS originario. Il confronto è stato replicato in processi distinti.

| Sorgente | Rapporto | DR3 osservato | DR4 osservato | Modello DR4 da CALSPEC | Modello rispetto a DR4 |
| --- | --- | ---: | ---: | ---: | ---: |
| GD71 | F658N/F660N | 2,638386 | 2,602414 | 2,608689 | +0,241% |
| GD153 | F658N/F660N | 2,644750 | 2,608287 | 2,611737 | +0,132% |
| GD71 | F658N/F606W | 0,022707 | 0,022998 | 0,023233 | +1,021% |
| GD153 | F658N/F606W | 0,023237 | 0,023515 | 0,023636 | +0,518% |
| GD71 | F660N/F606W | 0,008606 | 0,008837 | 0,008906 | +0,778% |
| GD153 | F660N/F606W | 0,008786 | 0,009015 | 0,009050 | +0,385% |

Il rapporto stretto osservato cala dell'1,36% e dell'1,38% tra DR3 e DR4. Il simulatore riproduce gran parte della variazione per questi due standard. Restano da quantificare la covarianza degli errori XP nel rapporto e le componenti sistematiche, compresa la correzione di apertura ACS. Le prove native e i criteri di chiusura scientifica restano aperti.

Riproduzione sullo storage di ricerca con estrai.py, calibra.py OUTPUT e confronta.py RADICE_PACCHETTI RADICE_H OUTPUT SPETTRI ai pin di runtime del controllo simulato. Dati ESA Gaia elaborati dal Data Processing and Analysis Consortium (DPAC), distribuiti con licenza CC BY-NC 3.0 IGO. [Crediti e citazioni Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Miscellaneous/sec_credit_and_citation_instructions/) · [Gaia DR4, archivio ESA](https://arxiv.org/abs/2612.02808) · [Controllo simulato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/51c590278ec40623f2775fd7165bb28d26eb4147)