# BKL-046 · Trasporto Qt del testimone v349

Il testimone Qt ha trasmesso un frame tramite QFile su una pipe locale. Windows ha restituito il PID del testimone originale e il padre ha verificato il frame usando il suo handle. Il secondo scenario ha usato QProcess e un helper diretto. In quel caso il PID della pipe apparteneva all'helper e il padre ha verificato la relazione padre–figlio. I riscontri sono identici in replica.

Il binario PixInsight installato contiene il simbolo openForReadWrite. Gli script distribuiti mostrano scrittura con File e l'uso di flush. Il testimone PJSR preparato usa v8, la pipe locale fissata dal launcher e soli caratteri ASCII. Le quattro prove Node ne verificano il contratto con API simulate.

QFile e QProcess sono stati eseguiti tramite PySide6. L'apertura della pipe dalla classe File di PJSR resta da provare sulla build installata, dopo revisione e ammissione R4. Nessuna esecuzione PixInsight o chiusura scientifica.

Fonte [Identità del client della pipe su Windows](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getnamedpipeclientprocessid).
