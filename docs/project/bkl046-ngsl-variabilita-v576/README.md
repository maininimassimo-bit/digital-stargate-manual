# BKL-046 · Variabilità storica nella coorte NGSL v576

Il controllo usa nove record Hipparcos I/239, uno per ciascuna identità già verificata. L'intervallo tra il 5º e il 95º percentile della magnitudine Hp è confrontato con gli scarti Gaia–HST di v575. Come diagnostica separata, per ogni stella si sottrae la mediana dei sei scarti in magnitudine e si riconverte il residuo in flusso. Il rapporto assoluto v575 resta il riferimento.

HD123657 è BY Boötis e il record Hipparcos ha codice di variabilità U. L'intervallo storico Hp è 5,04–5,18 mag (0,14 mag). Lo scarto mediano Gaia–HST è +0,116 mag. Dopo la sottrazione dell'offset comune rimane un residuo massimo di 7,63%. Per le altre otto stelle il massimo residuo per stella varia tra 1,52% e 4,07%.

La variabilità storica è dello stesso ordine dell'offset mediano. Le osservazioni Hipparcos e HST del 28 settembre 2003 e le misure Gaia DR3 del periodo 2014–2017 appartengono a epoche diverse. Anche Hp e le sei bande del confronto differiscono. L'analisi non stabilisce la causa dello scarto cromatico né l'indipendenza della scala di flusso. La chiusura scientifica resta aperta.

Il verificatore accetta i rapporti v575 e v573 tramite `--comparison` e `--cohort`. `--acquire` recupera i TSV dal catalogo pubblico. Una ripetizione offline sui nove TSV archiviati restituisce lo stesso rapporto. Le risposte originali sono conservate su H: fisico.

- [Identificazione di BY Boo in SIMBAD](https://simbad.u-strasbg.fr/simbad/sim-basic?Ident=V%2A+BY+Boo)
- [Catalogo originale Hipparcos ESA 1997](https://vizier.cds.unistra.fr/viz-bin/w/VizieR-3?-source=I%2F239%2Fhip_main)
- [Documentazione Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/index.html)
