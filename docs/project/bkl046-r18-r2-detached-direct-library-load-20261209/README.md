# Inizializzazione delle DLL con token ristretto su DSG-Shared

Il testimone x64 chiama una sola volta `LoadLibraryExW` per bersaglio. Esce con 37 se il caricamento riesce. In caso di errore legge subito `GetLastError` e restituisce 65536 più il codice Win32. I 30 avvii usano `DETACHED_PROCESS` e confrontano il controllo a privilegi disabilitati con il token ristretto della matrice precedente. Il processo viene creato sospeso e la lista dei SID restrittivi viene verificata prima dell'avvio. Per i moduli Windows la ricerca esplicita usa System32. Per le librerie Python usa anche la cartella privata del testimone, con file verificati prima e dopo tramite il manifest del runtime. [LoadLibraryExW](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-loadlibraryexw) · [Formato PE](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)

| Bersaglio | Controllo | Token ristretto |
| --- | --- | --- |
| `ws2_32.dll`, `oleaut32.dll`, `crypt32.dll`, `bcrypt.dll` | Caricato | Caricato |
| `user32.dll`, `ole32.dll` | Caricato | Win32 1114 |
| `libffi-8.dll`, `_socket.pyd`, `_decimal.pyd` | Caricato | Caricato |
| `libcrypto-3-x64.dll`, `libssl-3-x64.dll`, `_ctypes.pyd`, `_hashlib.pyd`, `_ssl.pyd` | Caricato | Win32 1114 |
| DLL deliberatamente assente | Win32 126 | Win32 126 |

Il test riproduce l'errore di inizializzazione prima di ogni chiamata a `PyInit_*`. Le tabelle di import di `_ctypes.pyd` e `libcrypto-3-x64.dll` orientano l'indagine rispettivamente verso `ole32.dll` e `user32.dll`. Una chiamata a `LoadLibraryExW` può inizializzare dipendenze del bersaglio, quindi il codice 1114 non identifica il singolo inizializzatore responsabile. [DllMain](https://learn.microsoft.com/en-us/windows/win32/dlls/dllmain)

La prova usa file di replica, nessun handle standard ereditato e nessuna chiamata a un modulo Python già importato. Restano da verificare il launcher completo e il contesto SCM. Il rapporto copre il testimone locale e lascia separata l'ammissione R4.
