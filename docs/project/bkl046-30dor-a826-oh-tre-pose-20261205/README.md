# BKL-046 · Segnale OH A826 sul supporto comune alle prime tre pose

Il confronto rilegge per impronta i FITS del cielo e delle tre pose in tutti i 24 IFU. I campioni devono identificare lo stesso pixel del rivelatore, cadere nella stessa banda e avere DQ valido e varianza finita. Restano necessari almeno otto campioni comuni per banda. La verifica riproduce le misure appaiate delle prime due pose e controlla che l'intersezione con la terza possa solo ridurre il supporto.

| Posa | Slice comuni al centro | Mediana posa meno cielo, conteggi/s | Slice positive |
| --- | ---: | ---: | ---: |
| 1 | 1096 | 20,546 | 1094 |
| 2 | 1096 | 20,167 | 1093 |
| 3 | 1096 | 20,677 | 1093 |

La mediana appaiata della terza posa meno la prima è +0,457 conteggi/s, e meno la seconda è +0,228. Le differenze rispetto al cielo dei controlli a ±8 Å restano sotto 0,010 conteggi/s in valore assoluto. Escludere un rivelatore alla volta sposta di al massimo 0,394 conteggi/s una delle tre mediane centrali. Le slice sono misure dello stesso sistema di rivelazione, non repliche statisticamente indipendenti.

La misura è precedente alla calibrazione di flusso, alla sottrazione del cielo e al ricampionamento. Restano da verificare la quarta posa, il modello del cielo e il legame con il residuo sul cubo ricostruito. I 24 rapporti IFU sono stati riletti nell'archivio con SHA-256 d543f34f31557c44233511fb4599b7dd9ca2ed6dca560639a34f11439cd84de1.

- [Confronto sul supporto delle prime due pose](../bkl046-30dor-a826-oh-pixtable-appaiate-20261205/README.md)

Le due sintesi hanno prodotto lo stesso SHA-256 **5bfcfe4ebe16e54efa86b75b54aedd57b1c34dc1bcfc1fdd55b9558f3634f653**.
