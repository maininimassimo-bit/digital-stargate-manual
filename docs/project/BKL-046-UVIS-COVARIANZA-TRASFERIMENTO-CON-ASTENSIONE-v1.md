# BKL-046 — Trasferimento degli intervalli UVIS con verifica del supporto

L'esperimento NOISE_FLUX/3 rilegge 9.796 misure d'apertura da archivi verificati di Omega Centauri, NGC 2808 e NGC 1850. Le pose brevi e lunghe di NGC 1850 restano nello stesso gruppo e vengono escluse entrambe quando il campo è in verifica. Per ciascun raggio, i soli blocchi di calibrazione dei due campi sorgente determinano le soglie. I blocchi di verifica del campo bersaglio restano esclusi.

Si suddividono gradiente e deviazione prevista in tre fasce per variabile. Un intervallo condizionato richiede, nella stessa combinazione di fasce, almeno 36 aperture e quattro blocchi da ciascun campo sorgente. Inoltre entrambe le variabili devono rientrare negli intervalli osservati di ciascun campo. Si conserva l'astensione quando manca il supporto. Con le sole fasce, 119 aperture di NGC 2808 ricadono in celle candidate. Nessuna rientra anche negli intervalli di entrambi i campi sorgente. La regola completa si astiene su tutte le 4.896 misure di verifica, distribuite su 12 combinazioni di campo, durata e raggio.

Il confronto sulle pose lunghe NGC 1850 mostra cosa succede senza astensione. L'inviluppo usa il maggiore dei due moltiplicatori empirici nominali al 95%. L'ampiezza indicata è la semiampiezza mediana in elettroni.

| Raggio | Campione aggregato | Inviluppo tra campi | Aumento semiampiezza |
| ---: | ---: | ---: | ---: |
| 3 px | 373/472 | 434/472 | 2,53× |
| 5 px | 353/475 | 411/475 | 2,04× |
| 9 px | 246/476 | 399/476 | 3,14× |

Aumentare l'ampiezza al massimo osservato nei campi sorgente migliora la copertura, che resta sotto il 95% anche dopo l'aumento. L'astensione evidenzia la distanza fra i domini di calibrazione, senza attestare che il metodo funzioni su dati accettati oppure che le soglie scelte siano universali. I residui includono scena, registrazione e rumore. Le aperture e le pose condivise limitano l'interpretazione statistica. Per chiudere NOISE_FLUX/3 servono misure indipendenti in domini con supporto effettivamente comune e la prova nativa.

Due ricalcoli su DSG-Shared hanno prodotto gli stessi byte. Il programma misura.py riceve una nuova directory di output con il protocollo, la radice degli archivi su H e la directory delle librerie. Zero chiusure scientifiche e zero avvii di PixInsight.

Rapporto SHA-256 `ef3be9dcd99e0ea1084e909b6afefbc3def6baf1428c66c0918b49e7141a9882`. Il fascicolo `BKL046-UVIS-covarianza-trasferimento-con-astensione-v1.zip` è stato verificato su H fisico. SHA-256 `90edadff0312d8aee71f389f8a41a1509bb82c27691a634ca6ca77eeab5b370e`.
