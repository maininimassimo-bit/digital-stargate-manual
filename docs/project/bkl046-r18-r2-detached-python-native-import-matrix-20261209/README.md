# Import nativi di Python sotto token ristretto su DSG-Shared

La replica riusa lo stesso interprete Python a 64 bit, lo stesso inventario di 781 file e le due liste di SID del collaudo precedente. Ogni processo figlio esegue un solo import con `DETACHED_PROCESS`, `-I -S -B` e tre handle esplicitamente ammessi per i flussi standard. Il codice 37 con marker indica il completamento del testimone. Il riscontro include 16 esecuzioni ordinarie e quattro esecuzioni con debug dei soli figli creati dal test.

| Modulo | Controllo | Token ristretto |
| --- | --- | --- |
| `json`, `mmap`, `_decimal`, `_socket` | 37 con marker | 37 con marker |
| `_hashlib`, `ssl`, `_ctypes`, `ctypes` | 37 con marker | 1 con errore di inizializzazione DLL |

Per `ssl` e `ctypes` l'errore è riportato rispettivamente da `_ssl` e `_ctypes`. Con e senza debugger i due moduli tracciati hanno restituito lo stesso codice e lo stesso marker per ciascun profilo. Entrambi i profili hanno raggiunto il breakpoint iniziale. Il debugger ha riportato gli stessi insiemi di moduli per nome e categoria di percorso nei due profili per `_socket` (20 moduli) e per `_ctypes` (29 moduli), incluso `libffi-8.dll` per quest'ultimo. Gli eventi osservati attestano la mappatura dei moduli. La causa esatta dell'errore di inizializzazione resta da verificare. [Eventi di debug Win32](https://learn.microsoft.com/en-us/windows/win32/debug/debugging-events)

La prova riguarda soltanto la replica e i processi testimone. La verifica della lista di handle riguarda la configurazione di avvio. Il collaudo del launcher completo, il contesto SCM, l'ammissione R4 e l'esecuzione di PixInsight restano fuori dal perimetro di questa prova.
