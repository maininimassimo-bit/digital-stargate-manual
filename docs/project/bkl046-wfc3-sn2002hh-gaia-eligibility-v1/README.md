# BKL-046 · Selezione Gaia DR3 nel campo di SN 2002hh

Ho interrogato Gaia DR3 con un cono di raggio 0,03105 gradi derivato dalla WCS UVIS2 della prima F606W. Il filtro richiede magnitudine G ≤ 21, RUWE ≤ 1,4 e una soluzione astrometrica a cinque o sei parametri con moto proprio. Ho conservato la query, la risposta e le impronte. Le coordinate sono state propagate separatamente all’epoca di ogni posa con il moto proprio lineare, senza parallasse annuale né rifit del campo. [Modello dati Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html) · [Acquisizione](gaia-custodia.json)

Delle 121 sorgenti estratte, 38 cadono nell’area comune con il margine di 40 pixel di tutte le nove pose. Ho applicato il filtro fotometrico originale, compresi i veto per qualità sul nucleo, incertezza, fondo e isolamento. Nessuna sorgente passa in una delle nove pose.

| Primo veto | Valutazioni posa–sorgente |
| --- | ---: |
| Qualità del nucleo | 269 |
| Vicino entro il raggio di isolamento | 60 |
| Scarto del picco | 8 |
| Qualità o incertezza dell’apertura | 5 |

Lo scarto del picco è il primo veto nel 2,34% delle valutazioni Gaia, rispetto al 36,99% nella selezione dei massimi locali dello stesso campo. Le due selezioni hanno coorti di dimensione e composizione diverse. Il risultato documenta il collo di bottiglia per ciascuna selezione, senza stimare l’effetto causale del metodo di centratura. Rimane da verificare la ripetibilità dei picchi su una visita con un campione fotometrico ammesso. [Esito del campo con massimi locali](../bkl046-wfc3-sn2002hh-annulus-holdout-v1/README.md) · [Esiti per sorgente](riscontro.json)

La query è stata eseguita con il servizio Gaia presso ARI Heidelberg. Questo lavoro usa dati della missione Gaia dell’ESA, elaborati dal Data Processing and Analysis Consortium (DPAC). I finanziamenti per il DPAC sono stati forniti dalle istituzioni nazionali, in particolare quelle partecipanti al Gaia Multilateral Agreement.
