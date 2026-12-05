# Digital StarGate · Conoscenza BKL-046 e BKL-051 v21

La v21 riconcilia 54 file di 14 commit successivi alla v20. Gli identificativi dei Git blob coincidono con 25 copie su H: e 29 su K:. Riletta anche la v20 pubblicata. I due indici v21 sono identici e hanno SHA-256 eb03e3405f41d4cddcc6062518fc59636660af9ca31eaed4cc87bce82c140c77.

| Area | Esito verificato | Prerequisito per proseguire |
|---|---|---|
| BKL-046, depressione A826 | Il trasferimento empirico dai quattro controlli OH arriva allo 0,014% del contrasto locale osservato. Rimane una depressione importante dopo il fit sulle ali con traslazione e allargamento gaussiani. I cubi delle singole pose hanno supporto locale parziale e il prodotto combinato esce dall'inviluppo dei voxel già ricampionati. | Ripetere la combinazione a partire dalle tabelle dei pixel e confrontare il risultato con il cubo pubblicato. |
| BKL-046, ricostruzione delle pose | Le 11 invocazioni ESO e 238 voci SOF sono riconciliate. Le 140 dipendenze da intermedi hanno un produttore e un nome di uscita registrati nel log. Il sorgente EsoRex 3.12.3 è stato acquisito e verificato col checksum ESO. | Qualificare l'ambiente di ricostruzione e l'identità di MUSE 1.6.1 e del profilo LSF della posa cielo. Le ricette restano da eseguire. |
| BKL-051, driver e connettori | SetupAPI accetta l'INF AMD64 della beta QHY per entrambi gli ID USB della 695A. I connettori ASCOM risolvono staticamente tutti i 34 nomi importati dall'SDK. LastExposureStartTime legge l'ora di interrogazione dopo che l'immagine è pronta. | Qualificare installazione ed enumerazione sulla camera fisica. Misurare i confini di posa con un riferimento indipendente dal timestamp ASCOM. |
| BKL-051, misura ottica | Il percorso a impulsi associa i dati del fotodiodo a sei XISF sintetici integrali. Il banco recupera il gate 250–1030 tick negli intervalli 248–252 e 1028–1032 tick, con nove controlli negativi superati. | Qualificare e autenticare fotodiodo e riferimento temporale su hardware reale. Applicare poi il piano approvato. |
| R4 e MARS v12 | Prenotazione fe07f35f-ab77-430a-87b7-a529f2187768 trattenuta. PixInsight originale presente, emittente fermo e ancora, cartella di autorità, journal e ricevuta di rilascio assenti al controllo. | Acquisire il trust attestato applicabile alla v12, le revisioni firmate e il mandato del servizio delegato. Ricontrollare l'ancora amministrativa e completare il recupero sotto blocco. |

Il controllo conserva sette famiglie scientifiche, 25 assi e 19 criteri Owner aperti per BKL-046. In DSG-Shared la QHY695A continua a non essere rilevata. Il nuovo indice registra zero prove native e zero chiusure scientifiche.

- [Conoscenza v20](../DSG-conoscenza-BKL046-BKL051-v20-20261204/README.md)
- [30 Dor, confronto spaziale OH](../../project/bkl046-30dor-a826-oh-inviluppo-spaziale-20261204/README.md)
- [30 Dor, larghezza del profilo](../../project/bkl046-30dor-a826-larghezza-profilo-20261204/README.md)
- [30 Dor, grafo della riduzione ESO](../../project/bkl046-30dor-a826-grafo-riduzione-20261204/README.md)
- [R4, preflight delegato MARS v12](../../project/bkl046-mars-v12-preflight-pacchetto-delegato-20261204/README.md)
- [QHY695A, confronto dei driver](../../project/bkl051-f06-qhy695a-confronto-driver-20261204/README.md)
- [QHY695A, semantica temporale ASCOM](../../project/bkl051-f06-qhy695a-contratto-ascom-statico-20261204/README.md)
- [BKL-051, misura ottica dai file XISF](../../project/bkl051-f06-fotometria-impulsi-xisf-20261204/README.md)
