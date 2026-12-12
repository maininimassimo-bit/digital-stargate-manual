# Preflight del launcher BKL-051 F06 su DSG-Shared

Il collaudo carica i byte esatti di launcher/preflight-runtime.cjs dalla candidata installata. Verifica prima lo SHA-256 del modulo e dell'interprete Node. Eseguire con Node 24.22.3 passando a preflight-collaudo.cjs il percorso del modulo e un percorso d'uscita nuovo.

Sono stati verificati quindici scenari. Il modulo restituisce l'inventario nel caso valido e rifiuta gli altri quattordici, fra cui computer o runtime difforme, coordinatore installato difforme, figlio non disponibile, inventario malformato, altro processo padre, altra sessione grafica, sessione 0 assente o PixInsight già aperto. Il collaudo verifica anche l'ordine dei controlli, gli argomenti del figlio Python e il limite di tempo e di lettura.

In questo banco sono simulati la verifica del coordinatore installato e l'esito dell'inventario Windows. Le due esecuzioni hanno prodotto lo stesso SHA-256 3c7595118a56dc83a35eb86eb8bcc479934ea666b32ae651bf37dfb4446daaf6. La qualifica del preflight di produzione e l'ammissione R4 richiedono ancora i riscontri reali.
