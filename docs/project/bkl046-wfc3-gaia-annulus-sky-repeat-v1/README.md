# BKL-046 · Ripetibilità celeste dei picchi nell’anello fotometrico

Il confronto riguarda dieci coppie sorgente–epoca già abbinate a Gaia nel campo dello Stephan’s Quintet, nelle bande F438W, F606W e F814W. Sono stati ricostruiti i tre pixel validi più brillanti nell’anello 5–10 px per ciascuna misura. Le esposizioni di riferimento condivise sono deduplicate per osservazione, chip e coordinate intere. I 162 pixel sono quindi posizioni distinte nel rivelatore all’interno delle rispettive esposizioni. [Analisi precedente](../bkl046-wfc3-gaia-radial-color-attribution-v1/README.md)

La posizione celeste è stata proiettata nelle altre due pose della stessa banda con le WCS degli ingressi verificati. Il protocollo eredita una ricerca entro 2 px, soglia di ripetizione pari al maggiore fra 70 elettroni e il 35% del picco iniziale, SNR minimo 5 e soglia iniziale di 200 elettroni. L’assenza in entrambe le pose richiede copertura e sensibilità sufficienti in entrambe. La separazione massima fra pose nella stessa banda è limitata a 0,16 giorni. Il controllo sposta l’ancora di +12 px lungo X prima della proiezione. [Protocollo](protocollo.json)

| Esito | Posizione originale | Controllo spostato |
| --- | ---: | ---: |
| Ancora sotto i requisiti iniziali | 97 | 97 |
| Rilevato in entrambe le pose | 21 | 1 |
| Rilevato in una posa | 7 | 8 |
| Sotto soglia in entrambe con supporto sufficiente | 35 | 51 |
| Indeterminato | 2 | 5 |

Ridurre solo i 35 picchi sotto soglia in entrambe le pose al valore del quarto pixel più brillante, dove quei picchi compaiono nell’anello, porta sotto 100 mmag 3 dei 13 contrasti inizialmente a quella soglia o oltre. La mediana assoluta sui 13 scende da 357,37 a 197,59 mmag. I 17 contrasti inizialmente sotto soglia vi rimangono. [Riscontro per coppia e banda](riscontro.json)

È una diagnosi retrospettiva sul campione selezionato. Pose, sorgenti e contrasti condividono ingressi. Il controllo spostato dà un confronto descrittivo e il mancato riscontro indica un segnale sotto soglia secondo il protocollo. L’origine fisica dei singoli picchi resta incerta e la correzione richiede verifica su dati indipendenti. Nessuna chiusura scientifica viene attribuita alla prova.
