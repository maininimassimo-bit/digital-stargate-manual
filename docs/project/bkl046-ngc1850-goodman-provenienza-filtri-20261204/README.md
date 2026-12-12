# BKL-046 · Provenienza dei filtri Goodman per NGC 1850

Verificate le impronte e i metadati dei sette fotogrammi scientifici e dei nove flat del programma NOIRLab 2017B-0147. In tutti i file la camera è Si 1110-111 e la ruota secondaria è vuota. Le sole schede FITS relative ai filtri sono FILTER e FILTER2. Il campo FILTER della ruota primaria registra le etichette riportate sotto. [NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)

| Etichetta FITS | Pose scientifiche | Flat |
| --- | --- | --- |
| Ha.6572/25 | 236, 237 | 149, 161, 173 |
| SII.6734/48 | 234, 235 | 174, 186, 198 |
| red continuum | 233, 238, 239 | 124, 136, 148 |

La documentazione NOIRLab conferma l'uso del filtro Hα con Goodman in modalità imaging e non fornisce la curva della configurazione del 2017. Il profilo [S II] utilizzato da Eigenthaler et al. con Goodman nel 2013 ha lunghezza d'onda efficace 6743 Å e FWHM 67 Å. Questi dati non stabiliscono la corrispondenza con l'etichetta del 2017 e il profilo resta escluso dal confronto quantitativo. Anche le curve del catalogo SAMI sono documentate per un'altra configurazione. Il catalogo ottico generale di SOAR ha restituito una verifica browser durante la consultazione. [Guida Goodman](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1523_2.pdf) · [Eigenthaler et al., §2 e Fig. 1](https://doi.org/10.1093/mnras/stv1037) · [Catalogo SAMI](https://www.ctio.noirlab.edu/soar/printpdf/book/export/html/102#page=2) · [Catalogo ottico SOAR](https://noirlab.edu/science/programs/ctio/telescopes/soar-telescope/filters)

Per il confronto quantitativo con HST e MUSE rimane da acquisire una serie numerica di trasmissione per ciascun filtro, con associazione documentata alle etichette del programma e alla configurazione Goodman. Il FITS del continuo rosso non riporta centro o larghezza. I flat vincolano la risposta spaziale integrata in banda. La replica dei metadati ha prodotto lo stesso SHA-256 AEAC753D69A90CD650F51DCBB960DB43E071E78761D078ECC662D46C3FDA1DA1. Curve acquisite, prove native e chiusure scientifiche in questo incremento: zero.

[Script di verifica](verifica.py) · [Riscontro](riscontro.json)
