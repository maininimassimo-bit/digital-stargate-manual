# Permessi del desktop temporaneo e caricamento Windows

Su DSG-Shared, il test crea due desktop temporanei sulla stazione corrente. Li mantiene inattivi e li chiude al termine. Il primo consente l'accesso al proprietario. Il secondo aggiunge una sola regola per il SID scelto per la replica. I descrittori della stazione e del desktop già esistenti sono stati riletti senza modifiche. I testimoni usano tre bersagli System32 e tre configurazioni di avvio, per un totale di 18 processi. [CreateDesktopW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-createdesktopw) · [Diritti dei desktop](https://learn.microsoft.com/en-us/windows/win32/winstation/desktop-security-and-access-rights)

| Verifica | Controllo | Token ristretto |
| --- | --- | --- |
| Quattro diritti specifici sulla stazione corrente | 4 concessi | 0 concessi |
| Quattro diritti specifici sul desktop corrente | 4 concessi | 0 concessi |
| Quattro diritti specifici sul desktop temporaneo riservato al proprietario | 4 concessi | 0 concessi |
| Quattro diritti specifici sul desktop temporaneo con regola per il ruolo | 4 concessi | 4 concessi |
| `win32u.dll` | Caricato nelle tre configurazioni | Caricato nelle tre configurazioni |
| `gdi32.dll` e `user32.dll` | Caricati nelle tre configurazioni | Win32 1114 nelle tre configurazioni |

I diritti sono verificati con `AccessCheck` sui descrittori letti, usando duplicati dei token dei processi testimone. I due desktop temporanei sono indicati esplicitamente all'avvio mediante `lpDesktop`. Per l'avvio di riferimento il campo è nullo e il test non ispeziona il desktop effettivamente assegnato al figlio. I testimoni non aprono finestre e non cambiano il desktop di input. [Diritti delle stazioni](https://learn.microsoft.com/en-us/windows/win32/winstation/window-station-security-and-access-rights) · [CreateProcessAsUserW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessasuserw)

Concedere i diritti verificati sul solo desktop temporaneo non ha cambiato l'esito. Resta da isolare l'effetto della stazione separata e resta aperta la causa esatta dell'inizializzazione. Questa prova non qualifica SCM, il launcher completo o l'ammissione R4.
