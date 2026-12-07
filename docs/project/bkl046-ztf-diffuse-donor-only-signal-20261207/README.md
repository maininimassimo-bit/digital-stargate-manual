# BKL-046 · Segnale indotto da una maschera ricavata da altre notti

La prova usa le acquisizioni congelate di Orione, M20 e Cigno e riapplica la regola di mascheratura già pubblicata. Per ciascuna notte di misura si inietta il filamento solo nelle altre tre notti, prima di calcolare le mediane delle celle. La notte misurata resta identica alla baseline. Il supporto DQ, i pixel utilizzati e il modello affine sono fissati. La differenza fra i due residui è quindi indotta dal cambio di maschera e dal conseguente cambio del fondo stimato. Il controllo a maschera congelata dà zero per costruzione, verificato con uguaglianza esatta degli array numerici.

La tabella si riferisce ai filamenti di sigma trasversale 160 px e picco 4 DN nelle tre notti di costruzione della maschera. La variazione media nell'apertura è espressa in DN e anche in percentuale del segnale controfattuale che sarebbe stato misurato se il filamento fosse stato iniettato nella notte valutata.

| Campo e posizione | Variazione media in apertura | Frazione del segnale controfattuale |
| --- | ---: | ---: |
| Orione, lato basso X | −0,157 a −0,015 DN | −15,21% a −1,49% |
| Cigno, lato basso X | −0,197 a 0 DN | −11,36% a 0% |
| Cigno, centro | −0,043 a +0,116 DN | −2,35% a +6,37% |
| M20, centro o lato basso X | 0 DN | 0% |

Il cambio del fondo può produrre sia eccessi sia deficit nella notte misurata. In Orione, con picco 16 DN e posizione centrale, il P90 della variazione assoluta lontano dal profilo raggiunge 0,58 DN. I casi a copertura insufficiente e le regioni lontane vuote sono mantenuti nel rapporto. Il test misura una risposta sistematica condizionata alla regola e ai dati scelti. Restano aperte la frequenza su popolazioni indipendenti e la validazione nativa.

Riproduzione con Python 3.12. Passare a `controllo-nullo.py` le directory delle acquisizioni originali, del banco fondo-guadagno, del runtime, delle iniezioni pixel, della maschera e della verifica Cigno, seguite da un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97. PixInsight è rimasto chiuso.
