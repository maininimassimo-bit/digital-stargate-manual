# BKL-046 — Somma della carica nelle scie realmente sature NGC288

Otto pose ACS/WFC F606W da 130 s, gain 2, sono state confrontate con due pose da 10 s. Gli otto riferimenti sono quelli che superavano il controllo di ripetibilità a raggio 12 px nelle pose brevi. Le sorgenti valutate sono escluse dal fit astrometrico. Tutti i 16 chip superano il controllo sulle ancore Gaia escluse dal fit, con P90 tra 0,339 e 0,414 px.

La misura usa i valori SCI registrati, con correzione PAM e divisione per il tempo di posa. Il bit 256 è ammesso soltanto nella componente connessa di saturazione che raggiunge il nucleo e rimane all'interno dell'apertura con margine di un pixel. Nell'apertura si escludono clipping ADC, altre componenti sature, vicini Gaia sufficientemente luminosi e supporto insufficiente. Il confronto usa entrambi i riferimenti brevi e i fondi 16–22 e 20–28 px.

| Visita MAST | Combinazioni campionate | Misurate | Entro 5% in tutti i confronti |
|---|---:|---:|---:|
| j9l9ab010 | 32 | 24 | 24 |
| j9l9ad010 | 32 | 17 | 17 |
| Totale | 64 | 41 | 41 |

Tutte le otto sorgenti dispongono di almeno una misura utile in ogni visita. Le 41 scie accettate misurano da 3 a 7 pixel in direzione verticale. Nei 164 confronti, raggruppati per sorgente e posa, l'errore relativo va da −2,21% a +2,25%. Le 23 combinazioni escluse hanno supporto insufficiente. Quattordici hanno almeno un pixel 4096 nell'apertura, dieci nel nucleo e nove nella scia. Le categorie possono sovrapporsi.

Il risultato convalida la somma diretta della carica entro questo campione selezionato e questi controlli. I 164 confronti riusano otto sorgenti e due pose brevi. La qualificazione generale richiede altri campi o strumenti, scie più estese, stima dell'incertezza e verifiche native del metodo destinato al rilascio.

- [STScI — linearità ACS oltre la saturazione](https://hst-docs.stsci.edu/acsdhb/chapter-4-acs-data-processing-considerations/4-7-generic-detector-and-camera-properties)
- [Riferimenti fotometrici nelle pose brevi](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/faaf8129ad77275e779e9b944ac2b8ac4d808582)
