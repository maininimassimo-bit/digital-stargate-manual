# BKL-046 MARS/ZTF, vincolo d'installazione per i piani V2

Il verificatore d'installazione candidato rilegge l'impronta del piano interattivo V2 dal piano di servizio. Controlla l'impronta della proposta R4 incorporata e la corrispondenza col soggetto scientifico per host, operazione, perimetro di sola lettura, FITS, PixInsight e manifest R4. Le ricevute ARB e RQ e il mandato di prova legano il piano di servizio, il piano interattivo e l'ImagePath esatto.

Il collaudo con chiavi di prova ha respinto una proposta sostituita con rinnovo delle impronte, il piano V1 con impronte ricalcolate, una proposta riferita a un manifest estraneo e la sua impronta errata. Ha verificato anche gli errori già previsti per firme, legami, scadenze e ImagePath. I parser effettivi Python del pacchetto da 59 file hanno poi riletto gli stessi byte dei due piani e respinto un piano alterato.

I piani in fixture sono pubblici e valgono soltanto come dati per il collaudo. Nessun servizio è stato configurato o avviato. L'installazione effettiva richiede le attestazioni e le revisioni di produzione.
