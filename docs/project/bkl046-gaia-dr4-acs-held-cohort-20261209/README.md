# BKL-046 | Verifica Gaia DR4 su tre sorgenti aggiuntive

Le tre sorgenti erano già fissate nel banco di covarianza Gaia DR3–ACS. Le corrispondenze DR4 sono probabili e univoche per questi identificativi. Tutte le righe osservate XP provengono dalla stessa partizione ESA VOParquet, verificata contro l'MD5 ufficiale. Le interrogazioni, la provenienza e la riproduzione sono incluse nel pacchetto. [Archivio Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_archive/sec_cu9arch_changes_compared_with_previous_version/ssec_cu9arch_bulk_download.html)

| Gaia source_id | Variazione F658N/F660N da DR3 a DR4 | Variazione F658N/F606W |
| --- | ---: | ---: |
| 740620316527646848 | −0,706% | +0,723% |
| 740629662375842048 | −1,036% | +0,622% |
| 740667801685447936 | −0,757% | −0,543% |

La diminuzione del rapporto a banda stretta compare in tutte e tre le sorgenti aggiuntive. Il verso della variazione con F606W dipende dalla sorgente. I valori sono fotometria sintetica con le curve congelate del banco ACS. Restano da propagare le incertezze fra release e da verificare la calibrazione assoluta. I due riscontri nuovi coincidono byte per byte. Il replay del banco DR3 ha verificato la struttura e 126 valori numerici, con discrepanza massima di 1,07×10⁻¹⁵ e serializzazione diversa.

Dati ESA Gaia elaborati da DPAC. Coefficienti e spettri campionati sono conservati nelle copie di ricerca H: e K:. [Crediti e citazioni Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Miscellaneous/sec_credit_and_citation_instructions/)