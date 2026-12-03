# BKL-046 · Forma dei profili CFA a raggio stellare RMS confrontabile

I due confronti archiviano 444 misure su M8–M20 e 512 su IC 1805, combinando stelle di verifica, parità, calibrazioni e depositi. I RAW e le calibrazioni sono riletti e i rapporti precedenti sono riprodotti esattamente. Le larghezze gaussiane restano quelle di M8–M20 in entrambi i campi. I profili sono confrontati sui medesimi pixel in apertura, dopo sottrazione della mediana dell’anello, azzeramento dei residui negativi e normalizzazione al flusso positivo in apertura.

| Indicatore, massimo P90 tra gruppi | M8–M20 | IC 1805 |
| --- | ---: | ---: |
| Scarto relativo del raggio RMS | 0,768% | 0,313% |
| Differenza di energia racchiusa a 2 px | 0,903 punti percentuali | 0,211 punti percentuali |
| Differenza di energia racchiusa a 4 px | 0,342 punti percentuali | 0,263 punti percentuali |
| Differenza del rapporto tra gli assi | 0,00822 | 0,00416 |
| Spostamento del centroide | 0,0493 px | 0,0286 px |
| Distanza in variazione totale tra profili | 2,65% | 1,08% |

La distanza in variazione totale è metà della somma degli scarti assoluti delle frazioni di flusso nei pixel. Il profilo è troncato dall’apertura e dalla maschera di supporto. Restano da qualificare ali esterne, risposta in frequenza, fotometria assoluta e confronto nativo. Per IC 1805 valgono anche i limiti di registrazione e dark-flat. Non si assegna una soglia di equivalenza a posteriori.

Per riprodurre usare verifica.py con il nome del campo (M8-M20 o IC1805), la cartella del rapporto di risoluzione, il rapporto M8–M20 usato come sorgente delle larghezze e tutti gli argomenti del programma originale, incluso un nuovo output. [Risoluzione M8–M20](../cfa-m8-m20-risoluzione-regioni-20261203/README.md) · [Trasferimento a IC 1805](../cfa-ic1805-risoluzione-trasferita-20261203/README.md)
