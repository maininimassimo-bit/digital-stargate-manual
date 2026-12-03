# BKL-046 · Area del pixel ACS, segnale diffuso e fotometria stellare

La fotometria diffusa nei FLC flat-fielded usa l'area nominale ACS/WFC. La precedente divisione per l'area geometrica locale introduceva una correzione indebita nei rapporti di brillanza diffusa. Il ricalcolo riprende i valori per esposizione, le stesse maschere DQ e lo stesso campionamento. I rapporti corretti sostituiscono i numeri FLC diffusi degli studi precedenti sulla fibra e sulla mappa. [Fotometria ACS](https://hst-docs.stsci.edu/acsdhb/chapter-5-acs-data-analysis/5-1-photometry).

| Regione | F658N, visita 02 / 01 | F660N, visita 02 / 01 |
|---|---:|---:|
| 87 posizioni del reticolo, intervallo | 0,992–1,007 | 1,279–2,181 |
| Centro scientifico | 0,993 | 1,539 |
| Fibra t30, seeing aggiunto da 1″ | 0,997 | 1,824 |
| Fibra t30, dopo sottrazione della corona | 1,015 | 1,746 |

La conclusione sul modello di fondo comune resta invariata sulle 87 posizioni. Con la correzione, F658N non aumenta in 47 posizioni. F660N rimane positivo in tutte le posizioni campionate.

Per le stelle è applicata la PAM WFC1 media ufficiale ai FLC, con controllo di identità del chip e coordinate. L'unica sorgente con due esposizioni accettate per visita in entrambe le bande dà un rapporto stellare F660N 0,996–0,998, a seconda del fondo, e 1,027–1,029 in F658N. Nei mosaici HLA il rapporto stellare F660N vale 0,697–0,868 sui tre oggetti, e circa 0,708 per la stessa stella. La differenza fra FLC ricalibrati e mosaici archivistici resta da verificare. L'aumento diffuso F660N nei FLC non si riproduce come semplice aumento di guadagno su quella stella. [PAM ACS WFC](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/pixel-area-maps).

Riproduzione con diffuso.py e stelle.py. Il file PAM originale è conservato su H:. Il JSON registra impronta e origine. Nessuna prova nativa eseguita.