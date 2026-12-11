# BKL-046 | Covarianza statistica Gaia DR4 nei rapporti ACS

La matrice di covarianza dei flussi campionati GaiaXPy 3.0.0 è ricostruita dalla correlazione tra campioni e dagli errori di flusso. I pesi fotonici delle dodici pose ACS sono ricavati applicando la stessa quadratura del confronto originario ai vettori della base canonica della griglia. Il prodotto scalare ricostruisce il flusso integrato di ogni posa entro la tolleranza 2×10⁻¹⁴. Le due pose per filtro sono mediate prima di propagare le correlazioni tra filtri con W C Wᵀ. Per ciascuna sorgente, 100.000 estrazioni gaussiane dei tre flussi integrati verificano la propagazione lineare dei rapporti. Le due repliche producono lo stesso riscontro JSON. [GaiaXPy 3.0.0](https://pypi.org/project/GaiaXPy/3.0.0/) · [Coefficienti osservati e confronto ACS](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a4f62d41d29a76fb1db0e3b6a2a43144152b05dc)

| Sorgente | Rapporto | Incertezza formale relativa | Scarto simulazione / sigma formale |
| --- | --- | ---: | ---: |
| GD71 | F658N/F660N | 0,157% | +1,54 |
| GD153 | F658N/F660N | 0,142% | +0,93 |
| GD71 | F658N/F606W | 0,428% | +2,38 |
| GD153 | F658N/F606W | 0,377% | +1,37 |
| GD71 | F660N/F606W | 0,458% | +1,70 |
| GD153 | F660N/F606W | 0,405% | +0,95 |

L'approssimazione diagonale sovrastima l'errore del rapporto stretto e sottostima quello dei rapporti con F606W. Le sigma descrivono soltanto la componente formale degli spettri Gaia DR4 osservati. Lo scarto in sigma non incorpora gli errori CALSPEC, l'incertezza della simulazione o le sistematiche ACS. Dati ESA Gaia elaborati dal DPAC. [Crediti e citazioni Gaia DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Miscellaneous/sec_credit_and_citation_instructions/)