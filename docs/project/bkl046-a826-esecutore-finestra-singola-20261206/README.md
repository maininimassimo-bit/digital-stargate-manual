# BKL-046 · Esecuzione della finestra OH MUSE A826

L'esecutore riceve la finestra preparata dopo l'archiviazione immutabile della posa integrale, lo SHA-256 della ricevuta e il nome dello stage. Verifica gli ingressi con il ricevitore fissato e controlla i binari Debian prima di invocare la ricetta. Crea una directory di esecuzione nuova con SOF, log e prodotti. Usa i ruoli della SOF verificata con percorsi assoluti. La ricerca del modulo è limitata alla directory MUSE 2.8.7. Il processo riceve una home di lavoro vuota, locale C e due thread OpenMP. [Configurazione EsoRex 3.13.6](https://sources.debian.org/src/esorex/3.13.6%2Bds-1/etc/esorex.rc.in)

```bash
python3 -I -S -B esegui.py "$verificatore" "$pacchetto" "$sha_ricevuta" "$stage" "$nuova_directory"
```

Per ogni tentativo che raggiunge l'invocazione, la ricevuta lega i prodotti al cubo integrale, alla tabella di origine e all'archivio della posa. Conserva comando, codice di uscita, log e impronte. L'esecutore verifica gli ingressi anche dopo l'uscita e controlla l'intestazione primaria e l'allineamento FITS dei prodotti. Il comparatore deve poi controllare WCS, DATA, STAT e supporto sugli stessi cinque piani interni. I FITS del collaudo sono sintetici e contengono solo il framing necessario al test. Il collaudo non avvia EsoRex e non dimostra equivalenza scientifica.

I sei scenari offline coprono un successo, un codice di uscita diverso da zero, un cubo assente, un cubo troncato, un ingresso alterato durante l'esecuzione e un eseguibile difforme. Due repliche del report coincidono. La prova reale richiede il pacchetto della posa integrale appena archiviata e una finestra di risorse disponibile.
