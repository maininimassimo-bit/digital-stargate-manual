# BKL-046 — Verifica NTFS dell'installazione MARS

Il componente collega il validatore v431 ai descrittori restituiti da Windows per gli handle aperti. Tiene aperti gli oggetti durante l'inventario e il controllo degli hash, confronta l'identità NTFS con quella del percorso e rilegge le ACL al termine. La condivisione dei file è limitata alla lettura durante il controllo. Le ACL e l'identità dei componenti protetti restano prerequisiti del chiamante. Il lettore richiede READ_CONTROL e non legge né modifica la SACL. [API Windows GetSecurityInfo](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-getsecurityinfo) · [API Windows CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)

Sulla replica NTFS del pacchetto v427 sono stati verificati 804 file e 866 descrittori reali, letti due volte. Un'apertura in scrittura durante il controllo è stata respinta con Win32 32. Le prove negative hanno respinto una regola di scrittura del servizio sul runtime, un'ACL ereditata e una regola di diniego estranea alla policy. L'apertura in scrittura sulla replica è tornata disponibile dopo la chiusura degli handle.

La policy di produzione ha respinto il proprietario ordinario della replica. Il test positivo ha sostituito soltanto il SID del proprietario atteso nella copia in memoria della policy di collaudo, mantenendo le maschere, i flag e gli altri SID. Resta da qualificare la proprietà Administrators nell'installazione reale. La replica è identica. Nessun servizio, record canonico o prenotazione è stato modificato.

