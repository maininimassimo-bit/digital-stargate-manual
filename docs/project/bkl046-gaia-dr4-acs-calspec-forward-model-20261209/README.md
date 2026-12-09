# BKL-046 | Simulazione ufficiale Gaia DR4 e rapporti ACS

Gaia DR4 identifica GD71 e GD153 come corrispondenze probabili delle sorgenti DR3. Il catalogo XP indica 45/45 e 72/71 transiti BP/RP, rispettivamente. Le interrogazioni ADQL e le risposte CSV sono archiviate. I tentativi DataLink di scaricare i coefficienti osservati hanno restituito HTTP 503. [Corrispondenze DR3–DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_cross_match/ssec_dm_dr3_neighbourhood.html) · [Distribuzione Gaia XP DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_spectroscopy/ssec_dm_xp_continuous_mean_spectrum.html)

Il controllo genera coefficienti BP/RP da spettri CALSPEC con GaiaXPy 3.0.0, applica la calibrazione esterna DR4 con la correzione di ingresso e integra i flussi su griglia da 2 nm con le curve ACS delle dodici pose congelate. Il confronto ACS preesistente è riprodotto byte per byte. I coefficienti simulati includono la dispersione del modello strumentale. [Modello e calibrazione esterna Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Data_processing/chap_cu5pho/sec_cu5pho_specProcessing/cu5pho_ssec_specExtCalib.html) · [GaiaXPy 3.0.0](https://pypi.org/project/GaiaXPy/3.0.0/)

| Banda | Sorgente | CALSPEC | Gaia DR3 osservato | Modello DR4 da CALSPEC | Scarto vs DR3 |
| --- | --- | ---: | ---: | ---: | ---: |
| F658N/F660N | GD71 | 2,53734 | 2,63839 | 2,60869 | −1,13% |
| F658N/F660N | GD153 | 2,56255 | 2,64475 | 2,61174 | −1,25% |
| F658N/F606W | GD71 | 0,022622 | 0,022707 | 0,023233 | +2,32% |
| F658N/F606W | GD153 | 0,023195 | 0,023237 | 0,023636 | +1,72% |

Il modello DR4 sposta il rapporto stretto nella stessa direzione dell'allargamento gaussiano. Il confronto comprende due standard e un cambio di release, perciò l'attribuzione dei residui richiede i coefficienti DR4 osservati. La correzione di apertura ACS e la validazione nativa restano aperte.

Per la riproduzione, usare i pacchetti congelati nello storage con le impronte del manifest, aggiungere l'overlay GaiaXPy indicato dallo script e impostare OPENBLAS_NUM_THREADS=1. Eseguire prima simula-dr4.py in modalità Python isolata (-I -S -B), poi confronta.py con il runtime ACS su PYTHONPATH e i quattro argomenti RADICE_PACCHETTI RADICE_H OUTPUT SIMULAZIONE. Due esecuzioni hanno prodotto gli stessi byte. Dati ESA Gaia elaborati dal Data Processing and Analysis Consortium (DPAC).