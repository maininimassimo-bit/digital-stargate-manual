# BKL-046 — stelle Gaia nelle coppie N662 brevi e lunghe

Sono state confrontate le immagini N662 con pose brevi e lunghe nelle sei tessere di SMP16, SMP31, SMP34 e SMP71. Da Gaia DR3 sono state selezionate stelle con G tra 14 e 18, non duplicate, con RUWE ≤1,4, moto proprio fino a 10 mas/anno e senza un'altra sorgente del catalogo entro 4″. L'adattamento gaussiano ellittico sulle immagini ha prodotto 51 misure appaiate per 37 stelle distinte. Le occorrenze della stessa stella su tessere diverse restano riconoscibili. Per ogni stella si confronta la larghezza proiettata lungo l'asse STIS misurato per quella nebulosa. [Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html) · [DeMCELS DR1](https://datalab.noirlab.edu/data/demcels)

| Sorgente | Tessera | Mediana breve − lunga, stelle | Mediana breve − lunga, allargamenti nebulosi |
|---|---|---:|---:|
| SMP16 | LMC_c32_T16 | −0,529″ | −0,500″ |
| SMP16 | LMC_c36_T01 | −0,426″ | −0,425″ |
| SMP31 | LMC_c35_T15 | −0,074″ | −0,750″ |
| SMP34 | LMC_c36_T11 | −0,475″ | −0,450″ |
| SMP34 | LMC_c36_T12 | −0,477″ | −0,450″ |
| SMP71 | LMC_c43_T12 | −0,119″ | −0,300″ |

Per SMP16 e SMP34 i due contrasti descrittivi differiscono al massimo di 0,030″. Per SMP31 differiscono di 0,676″. Il solo contrasto fra le larghezze stellari mediane è quindi insufficiente a spiegare l'allargamento nebuloso adattato in quella tessera. Per SMP71 lo scarto descrittivo è 0,181″. Le larghezze stellari e gli allargamenti nebulosi sono quantità diverse. Resta da qualificare la trasferibilità a sorgenti di emissione e l'origine delle differenze residue.

Il confronto è stato replicato byte per byte con SHA-256 9f1beb0386cb5c202b1f8b46d073db37ffdd8ac237b0bdf808a8c583da59cd5c. Un'ellisse sintetica con assi noti ha verificato l'orientamento della proiezione. Le tabelle Gaia e i dodici FITS sono archiviati su H:. Il manifesto riporta URL e impronte. I programmi usano NumPy, Astropy e SciPy insieme ai rapporti STIS e DeMCELS già pubblicati. [Confronti nebulosi precedenti](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a5080dc066c47fb19a2ae574c1a65bf2aad039ae)
