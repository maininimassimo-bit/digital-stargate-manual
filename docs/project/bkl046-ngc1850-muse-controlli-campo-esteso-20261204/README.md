# BKL-046 · NGC 1850, controlli MUSE alla luminosità della 617

Il ritaglio di continuo delle quattro visite è stato esteso e ricentrato sulla posizione ICRS della sorgente 617, Gaia EDR3 4661271076597871488. Il raggio richiesto è 37,8″. Sono rimasti fissi la banda 517–519 nm, la registrazione, il catalogo e i criteri di selezione. Le traslazioni WCS sono intere entro 5,1 × 10⁻¹⁰ pixel. I 2.647.440 voxel finiti comuni ai ritagli precedenti e nuovi coincidono esattamente. Le impronte delle quattro acquisizioni sono in protocollo.json. [Archivio ESO e ritagli SODA](https://www.eso.org/cms/eso-data/programmatic-access.html)

Cinque controlli isolati entro una magnitudine sono rilevati nel continuo in tutte e quattro le visite. Due rientrano nella soglia di 0,5 magnitudini fissata in precedenza. La differenza in G dalla 617 è rispettivamente 0,0133 e 0,4311. La selezione è stata completata prima di acquisire gli otto ritagli spettrali. I cinque modelli di estrazione e le risposte F673N e F656N sono quelli del confronto precedente.

| Visita rispetto al 6 febbraio 2021 | Variazione della coppia 617/61 nei cinque modelli | Modelli con variazione assoluta maggiore della differenza fra i due controlli |
| --- | ---: | ---: |
| 7 dicembre 2020 | −7,55% … −3,33% | 2/5 |
| 18 dicembre 2020 | −8,96% … −4,67% | 4/5 |
| 20 dicembre 2020 | −6,15% … −3,05% | 1/5 |

Il 18 dicembre è la visita con più modelli oltre il riferimento costituito dai due controlli di luminosità simile. La variazione della coppia è negativa in tutti e 15 i confronti. I cinque modelli riusano gli stessi dati e due stelle forniscono una sola differenza di controllo per modello. Servono un campione più ampio e uno spettro indipendente della 617 per attribuire l'effetto alla sorgente o stimarne la significatività. Zero esecuzioni native e zero chiusure scientifiche.

I 12 FITS delle quattro visite sono archiviati su H. I report di selezione e di misura coincidono con le rispettive repliche. Verifica.py accetta la radice dell’archivio coordinatore, questa directory e i percorsi dei pacchetti Astropy/NumPy e SciPy. Misura-spettri.py usa gli stessi argomenti e accetta in più il percorso di un nuovo JSON di uscita. Acquisisci-spettri.py usa questa directory e registra le otto impronte nel manifesto di acquisizione.
