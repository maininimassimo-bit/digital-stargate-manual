# BKL-051 F06 · Confronto delle release del driver QHY695A

Sono stati analizzati tre pacchetti distribuiti da QHY. L'estrattore è stato verificato con OpenPGP e nessuno dei programmi d'installazione è stato eseguito. I due nuovi pacchetti sono stati riletti con SHA-256 dopo la verifica delle risposte HTTP parziali, della lunghezza, dell'ETag e di una sovrapposizione di 16 KiB. [Download ufficiali QHY](https://www.qhyccd.com/download/)

| Pacchetto | Driver dichiarato dall'INF | SetupVerifyInfFile su DSG-Shared |
|---|---|---|
| Stabile 2024-01-09 | QHY695A 1.0, 2020-06-16 | 0xE0000242, attendibilità del publisher non stabilita |
| Stabile 2024-12-27 | QHY695A 1.0, 2020-06-16 | 0xE0000242, attendibilità del publisher non stabilita |
| Beta 2026-06-03 | QHYCameras 26.05.12.1051, 2026-05-12 | 0x00000000, firma accettata |

Le due stabili contengono lo stesso INF e lo stesso catalogo x64 della 695A. La beta contiene un INF unificato che dichiara nella sezione AMD64 sia VID_1618/PID_6952 per la fase firmware sia VID_1618/PID_6953 per la fase operativa. Il catalogo x64 della beta ha firma Authenticode valida di Microsoft Windows Hardware Compatibility Publisher. Anche le firme dei due file SYS x64 risultano valide. Gli involucri AllInOne e gli installer interni esaminati sono privi di firma Authenticode. [Verifica Windows degli INF tramite catalogo](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/using-setupapi-to-verify-driver-authenticode-signatures)

SetupAPI ha respinto ogni copia alterata degli INF con 0x800B0100 e ha accettato il controllo positivo USB incluso in Windows. I rapporti coincidono byte per byte con SHA-256 1bfa91f3391e81339b7b4eb4951bda3fac9e69ecb32ab7e88503317b11a380aa. I pacchetti sono sullo storage K:. Il risultato qualifica la firma del driver beta x64 come candidato per la 695A. La VM non rileva i due identificativi USB. Restano da verificare installazione, enumerazione, integrazione ASCOM e acquisizione, incluse le transizioni firmware e operative. Nessun avvio PixInsight o richiesta R4.
