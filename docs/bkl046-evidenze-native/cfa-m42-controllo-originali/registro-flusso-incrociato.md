# M42 · Residuo di registrazione e ripetibilità del flusso

Ho confrontato il residuo astrometrico dei riscontri Gaia accettati con l'errore di flusso misurato nei due verdi Bayer. Il calcolo usa 16 pose e le 24 stelle di verifica già fissate. Per ogni posa ho calcolato il riferimento di ciascuna stella sulle altre 15 e il guadagno relativo sulle 20 stelle di normalizzazione. Ho stimato il coefficiente che lega il flusso al residuo di registrazione usando soltanto le 20 stelle e le altre 15 pose. Anche i riferimenti interni usati per quel fit escludono la posa in verifica. [Protocollo](protocollo-registro-flusso.json)

| Variante | P95 errore assoluto di flusso | P95 dopo correzione | Spearman fra scarti assoluti |
| --- | ---: | ---: | ---: |
| Solo dark | 15,21% | 15,16% | 0,068 |
| Flat A | 15,20% | 15,03% | 0,075 |
| Flat B | 14,94% | 15,10% | 0,066 |

La correzione migliora il P95 in 8, 9 e 8 pose su 16. Le correlazioni delle associazioni effettive rientrano nell'intervallo osservato con le otto rotazioni degli identificativi in tutte e tre le varianti. Il controllo positivo recupera il coefficiente artificiale inserito sui residui osservati. Le due esecuzioni del rapporto sono identiche.

Su questo campione la distanza residua dai riferimenti Gaia predice debolmente gli scarti di flusso e il modello provato non fornisce un miglioramento coerente tra i flat. Il risultato riguarda i riscontri accettati in un singolo campo e il residuo rispetto alla proiezione Gaia. Le perdite di flusso prodotte da ricampionamento, PSF e Drizzle richiedono le prove dedicate già previste. [Rapporto](riscontro-registro-flusso.json)
