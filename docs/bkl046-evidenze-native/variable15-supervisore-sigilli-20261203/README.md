# BKL-046 · Controlli del supervisore dopo il terminale Variable15

Il candidato riusa la sequenza del supervisore già archiviato. Collega il marcatore di console al processo e alla prenotazione e rilegge legame, payload e sigilli prima della cattura, dopo la cattura e prima della chiusura. Verifica anche la corrispondenza tra identificativo del processo, istante di creazione e record dello storage. L’interprete deve mantenere attivi gli invarianti del verificatore.

Il collaudo usa i file effettivi prodotti dal bridge con risultati sintetici e finestre simulate. Il caso valido esegue una cattura e una sola chiusura. Marcatore errato o duplicato e payload alterato vengono respinti prima della cattura. Il cambio diagnostico durante la cattura o prima della chiusura impedisce la chiusura. Il rapporto è stato rigenerato con gli stessi byte.

Per riprodurre usare collauda.py con i moduli del dossier, la directory della prenotazione simulata prodotta dal collaudo del bridge, uno staging nuovo e un nuovo output. Resta la prova integrata con finestra reale, launcher e autorizzazione R4. Nessuna prova PixInsight è stata eseguita e il registro canonico non è stato modificato. [Custodia della diagnostica](../variable15-diagnostica-bridge-20261203/README.md)
