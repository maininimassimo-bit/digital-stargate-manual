# BKL-046 | Incertezza formale del confronto Gaia DR3–DR4

Per tre sorgenti già fissate nel banco ACS, il calcolo propaga le covarianze spettrali nei log-rapporti dei flussi sintetici. Per DR3 usa la covarianza proiettata dal prodotto campionato ESA decodificato. Per DR4 usa la covarianza dei coefficienti osservati propagata da GaiaXPy e integrata sulle stesse curve ACS. La covarianza fra release resta ignota. Perciò il controllo riporta l'intervallo ammesso per l'errore formale della differenza. Per ogni rapporto, il limite superiore è la somma delle due sigma, corrispondente a una correlazione di −1 fra i due log-rapporti. [Confronto degli spettri osservati](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/5f8279843754550770e5b521c4f404e811f2e696)

| Sorgente | Sigma formale massima del log-rapporto F658N/F660N, espressa in percentuale | Variazione assoluta / sigma formale massima |
| --- | ---: | ---: |
| 740620316527646848 | 1,076% | 0,66 |
| 740629662375842048 | 0,361% | 2,88 |
| 740667801685447936 | 0,352% | 2,16 |

In due sorgenti il calo del rapporto a banda stretta supera due sigma per ogni correlazione fra release ammessa dai due errori marginali. Nella terza il limite conservativo è 0,66 sigma. Il calcolo riguarda l'incertezza statistica formale e non include le sistematiche delle due calibrazioni, della risposta ACS o degli spettri. Le due repliche producono lo stesso JSON. Il confronto con il report DR3 originario è numericamente equivalente con scostamento massimo 1,07×10⁻¹⁵. Dati ESA Gaia elaborati da DPAC. [Crediti e citazioni Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Miscellaneous/sec_credit_and_citation_instructions/)