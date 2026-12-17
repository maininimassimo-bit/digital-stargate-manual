# Dipendenze Windows del caricamento con token ristretto

Su DSG-Shared, ogni testimone x64 chiama una volta `LoadLibraryExW` con ricerca System32. Per ciascuno degli otto bersagli il collaudo esegue un figlio ordinario e uno sotto debugger, sia con il token di controllo a privilegi disabilitati sia con la lista ristretta precedente. Sono 32 avvii. Per ogni figlio è verificata la lista dei SID restrittivi prima di riprenderne l'esecuzione. [LoadLibraryExW](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-loadlibraryexw) · [Eventi di debug Win32](https://learn.microsoft.com/en-us/windows/win32/debug/debugging-events)

| Bersaglio | Controllo | Token ristretto |
| --- | --- | --- |
| `win32u.dll`, `combase.dll`, `rpcrt4.dll` | Caricato | Caricato |
| `gdi32.dll`, `gdi32full.dll`, `imm32.dll`, `user32.dll`, `ole32.dll` | Caricato | Win32 1114 |

Il codice di uscita coincide con e senza debugger in ogni caso. Tutte le tracce raggiungono il breakpoint iniziale e riportano una mappatura System32 per il bersaglio. Gli insiemi delle coppie nome e categoria di percorso coincidono tra i due profili per ciascun bersaglio. Dopo gli avvii, la rilettura dei file di riferimento System32 ha restituito le stesse impronte SHA-256 registrate prima della prova.

Nella tabella di import statici, limitata agli otto bersagli, `gdi32.dll` e `imm32.dll` importano entrambe `win32u.dll`, che si carica come bersaglio autonomo. `user32.dll` importa `gdi32.dll` e `win32u.dll`. `ole32.dll` importa `gdi32.dll`, `user32.dll` e `combase.dll`. Queste relazioni orientano il prossimo controllo sulle risorse grafiche accessibili al token. Gli eventi di mappatura e gli import statici lasciano aperta la causa esatta dell'inizializzazione. [Formato PE](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)

La prova riguarda processi testimone in replica. SCM, il launcher completo e l'ammissione R4 richiedono evidenze proprie.
