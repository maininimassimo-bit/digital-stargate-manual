# BKL-046 | Eseguibili minimi per isolare il guasto del loader

La replica genera due immagini PE32+ temporanee da 1.536 byte. Ognuna indica un solo import, RtlExitUserProcess da ntdll.dll o ExitProcess da kernel32.dll, e passa il valore fisso 37. Non incorpora CRT, risorse o TLS. Il codice controlla le directory PE, il descrittore di import e la stabilità dei byte.

| Immagine | Controllo, con e senza debugger | Token con lista restrittiva, con e senza debugger |
| --- | --- | --- |
| Testimone con import ntdll.dll | 37 | 0xC0000142 |
| Testimone con import kernel32.dll | 37 | 0xC0000142 |

Nei controlli si osserva il breakpoint iniziale del debugger. Nei figli ristretti si osservano l'immagine e i caricamenti di ntdll.dll, kernel32.dll e kernelbase.dll, poi l'uscita senza breakpoint. Il guasto si riproduce senza i programmi cmd.exe o Python e senza le loro dipendenze proprie. Il risultato non identifica la DLL o la risorsa responsabile e non qualifica il launcher di produzione. [Formato PE](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) · [Eventi di debug](https://learn.microsoft.com/en-us/windows/win32/debug/debugging-events)

Per riprodurre, usare il Python firmatario con -I -S -B passando diagnostica.py e un nuovo output JSON assente. I due eseguibili sono generati nel banco e rimossi con la cartella temporanea. Le loro impronte sono nel rapporto. Nessuna modifica alle ACL esistenti o al registro R4. Nessuna richiesta di ammissione o esecuzione PixInsight.

La prima revisione indipendente della v1 ha rilevato un WinError 5 intermittente durante la pulizia del testimone kernel32, prima del rapporto. Il secondo tentativo ha riprodotto il risultato della v1. La v2 attende lo stato segnalato del processo dopo aver continuato l'evento terminale e ritenta per un massimo di un secondo la sola pulizia del percorso temporaneo già verificato per errori 5 o 32. Dieci replay locali della v2 hanno prodotto byte identici. La causa esatta dell'errore di pulizia non è stata isolata.
