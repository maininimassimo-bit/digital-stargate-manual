# BKL-046 — Evidenze della finestra vincolate al rilascio R4

Il controllo associa osservazione, azione di chiusura e scomparsa della finestra alla stessa richiesta, prenotazione, immagine del processo, PID e ora di creazione. Verifica le impronte di schermata, albero di accessibilità e console. Il messaggio terminale deve identificare lo script e il record finale dei reperti. L'uscita deve essere zero ed essere osservata sull'handle Win32 originale. Il verificatore inserisce il riscontro della finestra nella ricevuta di custodia insieme alla verifica dei 24 XISF.

| Caso | Chiamate di rilascio | Registro isolato |
| --- | ---: | --- |
| Evidenze complete | 1 | Rilascio confermato |
| Handle finestra diverso | 0 | Prenotazione trattenuta |
| Prenotazione diversa nell'azione | 0 | Prenotazione trattenuta |
| Finestra con dialogo attivo | 0 | Prenotazione trattenuta |
| Scomparsa attestata prima dell'uscita | 0 | Prenotazione trattenuta |
| Risposta di rilascio persa | 1 | Rilascio confermato alla rilettura |

Il processo testimone ha un handle reale. Il banco ha riusato una schermata del collaudo v619 e ha generato le dichiarazioni della finestra per ciascun caso dopo l'uscita del testimone. I dati sono marcati come fixture. Resta da collegare e collaudare l'osservatore grafico vivo prima della chiusura sotto la stessa prenotazione. Nessun avvio di PixInsight o ammissione di produzione.

[Riscontro](riscontro.json) · [Verificatore finestra](verifica-finestra.py) · [Banco R4](collauda.cjs)
