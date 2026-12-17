# BKL-046 | Diagnosi dell'avvio con token ristretti nella replica R18

Il banco riusa la copia del runtime Python con DACL protette. Confronta il suo avvio, con import innocui di json e ctypes, con quello di `cmd.exe` di Windows. Le due sonde restituiscono 37 se raggiungono il codice di test. Non vengono modificati desktop, stazione finestra, ACL del sistema o impostazioni del servizio.

| Profilo di avvio | Python | cmd.exe |
| --- | --- | --- |
| Ordinario | 37 | 37 |
| Privilegi disabilitati, nessun SID restrittivo | 37 | 37 |
| SID di ruolo, World e BUILTIN Users | 0xC0000142 | 0xC0000142 |
| Stesso insieme più il SID di logon già presente | 0xC0000142 | 0xC0000142 |

Nei due profili con SID restrittivi, entrambi gli eseguibili falliscono sia usando la selezione di desktop predefinita sia indicando esplicitamente il desktop corrente. Il banco rilegge l'insieme dei SID dal token primario dei processi sospesi prima di riprenderli. Le verifiche di accesso per impersonazione mantengono gli stessi esiti nelle due configurazioni. [CreateProcessAsUserW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessasuserw) · [Tabella NTSTATUS](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-erref/596a1078-e883-4972-9bbc-49e60bebca55)

Il problema si riproduce con un eseguibile di sistema, quindi il riscontro non lo attribuisce a una dipendenza specifica di Python. Il banco identifica la combinazione di avvio che lo riproduce. La risorsa o la DLL che fallisce, le condizioni del servizio SCM e l'avvio operativo restano da qualificare.

Riprodurre su DSG-Shared con l'interprete già fissato, `python -I -S -B diagnostica.py nuova-replica.json`. Le due repliche locali hanno SHA-256 `1523fe3d2b470b01211855248e3faa98533b8d038b71011b2add9cbc186d5693`. Nessuna firma, richiesta di ammissione o esecuzione PixInsight.
