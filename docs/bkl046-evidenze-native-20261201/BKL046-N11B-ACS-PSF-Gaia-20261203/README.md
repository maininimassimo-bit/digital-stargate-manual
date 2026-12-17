# BKL-046 · Riscontro Gaia DR3 per la selezione PSF su N11B

La query del catalogo Gaia DR3 ha restituito 155 sorgenti in un cono di raggio 0,009°. Dieci ricadono nell'area interna del ritaglio ACS. Per le misure sono state usate le epoche delle esposizioni HST ricavate da EXPSTART ed EXPEND negli originali, con propagazione lineare dei moti propri disponibili. Le stesse soglie di peso, centro, forma e residuo del fit sono state applicate con WCS nominale e con la traslazione relativa della seconda visita già congelata.

Nessuna delle dieci posizioni porta a una misura accettata in una delle otto immagini con i due allineamenti testati. Il riscontro riguarda la ricerca diretta alle posizioni previste. Per verificare gli abbinamenti occorre misurare e convalidare l'offset astrometrico assoluto o usare un catalogo stellare HST. La PSF empirica resta da qualificare.

Per riprodurre, usare acquisisci.py con query.adql e poi verifica.py con il catalogo ottenuto, i runtime Astropy/NumPy e SciPy e la radice dell'archivio. Il CSV originario è archiviato su H: e O:. Nel fascicolo GitHub si conservano query, impronta, codice e risultato.

Dati ESA/Gaia elaborati dal Data Processing and Analysis Consortium. [Documentazione Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/).