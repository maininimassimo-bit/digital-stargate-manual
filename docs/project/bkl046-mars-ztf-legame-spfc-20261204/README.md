# BKL-046 MARS · Legame tra risposta ZTF r, QE e Gaia DR3/SP

La risposta ZTF r dei due archivi coincide, include filtro e CCD e ha 3.203 nodi tra 549,69 e 739,48 nm. La libreria PixInsight installata contiene una sola voce «Ideal QE curve», con valore 1 a tutti i nodi da 1 a 2.500 nm. La sua applicazione lascia invariata la risposta su tutta la banda. La curva ZTF r è un artefatto del piano e va verificata tra le curve effettivamente disponibili al processo.

Il wrapper installato è stato riletto e vincolato alla stessa impronta del riscontro Gaia. Il parametro del filtro per una vista monocromatica è `grayFilterName`, mentre `R` è il canale della definizione XSPD. La QE si seleziona separatamente con `deviceQECurveName`. Il controllo della disponibilità Gaia usa `get-info` e `dataRelease=4`. La convenzione fotonica va verificata nella prova nativa. Negli spettri archiviati, sostituirla con quella energetica sposta fino a 1,283 punti percentuali a Orion e 4,265 a M20, dopo la rimozione di un solo fattore scalare.

Due esecuzioni offline hanno restituito lo stesso rapporto. I quattro controlli respingono QE non unitaria, intervallo insufficiente, nome duplicato e canale errato. Il rapporto raccoglie i riscontri richiesti prima della calibrazione nativa. Nessuna richiesta di ammissione o avvio di PixInsight da parte di questa verifica.
