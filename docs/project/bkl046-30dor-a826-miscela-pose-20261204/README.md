# BKL-046 · Inviluppo delle quattro pose archiviate nel cubo A826

I cinque canali delle pose ESO sono stati registrati sulla stessa griglia celeste del cubo combinato. In ciascun pixel abbiamo confrontato il contrasto del cubo con quello delle pose presenti. L'inviluppo più ampio consente pesi non negativi indipendenti per ogni canale, purché la somma dei pesi del canale sia uno. L'analisi richiede DATA e STAT validi in tutti e cinque i canali per ogni posa mantenuta.

| Ricampionamento | Pixel coperti da almeno una posa su 25 | Pixel con almeno due pose | A ±1,25 Å sotto / sopra l'inviluppo | A ±2,50 Å sotto / sopra l'inviluppo |
|---|---:|---:|---:|---:|
| Bilineare | 20 | 10 | 9 / 5 | 1 / 13 |
| Più vicino | 25 | 17 | 13 / 5 | 7 / 7 |

Il confronto è numerico e usa tolleranza 0,05, senza attribuzione di significatività statistica ai conteggi. Le corone mostrano anch'esse punti fuori inviluppo. Il risultato indica che combinare voxel dei cubi individuali già ricampionati non ricostruisce in modo affidabile il prodotto storico. Il log originale registra drizzle con pixfrac 0,6 e scarto median-based a 10 sigma. Quel passaggio lavora prima della ricostruzione finale dei voxel.

Nel solo campione appaiato disponibile, escludere la terza posa dalla media a pesi uguali rende il contrasto più negativo, con variazione mediana fra −36 051 e −29 045 a ±1,25 Å, su cinque o tre pixel a seconda del ricampionamento. La quarta posa non ha supporto valido sul bersaglio nei ritagli archiviati. La differenza fra campioni impedisce un'attribuzione globale a una posa. Il passo necessario per attribuire il difetto alla combinazione è ritrovare o rigenerare gli intermedi pixel-table e ripetere il drizzle storico con e senza ciascuna posa.

I contrasti sono in 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹ per pixel. Rapporto e replica archiviati su H con SHA-256 5fd04059424bb959a6190af7581f57d70757e63ef597fb9e3de1d81f983f6125. Nessuna prova nativa o chiusura scientifica.

[Confronto fra pose sul campo appaiato](../bkl046-30dor-a826-oh-campo-appaiato-20261204/README.md)
