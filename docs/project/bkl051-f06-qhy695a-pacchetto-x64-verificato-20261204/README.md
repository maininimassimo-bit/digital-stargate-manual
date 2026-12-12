# BKL-051 F06 · Copertura del catalogo QHY695A x64

SignTool Microsoft 10.0.26100.9457 ha accettato il catalogo QHYCamerasx64.cat con la policy dei driver kernel. La verifica esplicita contro quel catalogo ha accettato QHYCameras.inf, QHYCameras_FW.sys e QHYCameras_IO.sys. Ha rifiutato una copia alterata dell'INF e una copia alterata del driver firmware. Il SignTool usato ha firma Authenticode valida di Microsoft Corporation. [Verifica tramite SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/using-signtool-to-verify-a-file-signature)

Entrambi i rami AMD64 registrano WdfCoInstaller01009.dll. Nelle rispettive sezioni CoInstallers la direttiva CopyFiles è commentata. Il DLL è nel programma di installazione, ha firma Authenticode Microsoft valida e non è membro del catalogo QHY. Su DSG-Shared il DLL non era presente in System32. Quindi la verifica dell'INF e dei driver non qualifica un'installazione diretta limitata a quei tre file. DrvInst.dll e DrvUninst.exe restano anch'essi fuori dal catalogo verificato.

L'installer ASCOM contenuto nella beta e le sei librerie ispezionate non hanno una firma Authenticode. La piattaforma ASCOM e il connettore QHY sono componenti distinti. La validazione richiede ancora il collaudo di installazione supportato, la registrazione ASCOM, l'enumerazione firmware e operativa e un'acquisizione sulla 695A-M.

I cinque file driver esaminati sono stati archiviati su K con rilettura SHA-256. I due rapporti coincidono byte per byte con SHA-256 822b6cb4750479f8e4ef25e3aed0e31914d21e066f9ba11207295f7efa6c1a50. Nessuna modifica al Driver Store o a System32, registrazione ASCOM, ammissione R4 o esecuzione PixInsight.

[Confronto delle tre release QHY](../bkl051-f06-qhy695a-confronto-driver-20261204/README.md)
