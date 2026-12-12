# BKL-046 N11B · Canali di accessibilità della finestra Qt esistente

Il controllo in sola lettura ha vincolato HWND, PID, tempo di creazione, sessione e le tre impronte R4 della finestra PixInsight già aperta per MARS v12. L'inventario è circoscritto alla sua finestra principale. Il controllo precedente riportava 102 discendenti UIA nello stato osservato allora. Il nuovo inventario ne riporta 96 nello stato corrente, con due letture concordi e due esecuzioni identiche.

- UI Automation ha esposto 93 elementi con ValuePattern, zero con valore dichiarato in sola lettura, zero provider TextPattern e zero corrispondenze con i selettori attesi della console. Erano presenti tre elementi Text e nessun elemento Document o Edit.
- L'enumerazione Win32 non ha trovato finestre discendenti con HWND distinti appartenenti al processo originale.
- Microsoft Active Accessibility ha esposto 97 oggetti, inclusa la radice. I soli tre oggetti con ruolo testuale erano Static Text. Non sono emersi oggetti con ruolo Text o Document. [Microsoft Learn, Active Accessibility](https://learn.microsoft.com/en-us/windows/win32/winauto/how-active-accessibility-works)

La prova ha interrogato soltanto i metadati dei provider. Nessun input, nessuna lettura del contenuto della console, nessun cambiamento del registro e nessun avvio PixInsight. L'esito riguarda lo stato della finestra osservata. La prova N11B ammessa dovrà ancora verificare se la console resa visibile dal proprio script espone i marker, e validare il canale di lettura sullo stesso HWND.

Gli script riusano il vincolo di identità di inventario-controlli.ps1, fissato per SHA-256. I due rapporti replicati hanno impronte 76E7A15468B767146F9A2B295C7D574490457DB6D41DCD624FD32AADBB119E49 e DAF764F4E8DD705BC7E9E6FEF3AA945AE7639C843A835AC21FC6210437CC8AA1.
