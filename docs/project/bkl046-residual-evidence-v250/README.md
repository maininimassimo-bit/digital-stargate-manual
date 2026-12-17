# BKL-046 — Confronto WHAM–MDW su quattro tessere di IC 1805

Il protocollo sceglie le quattro tessere più vicine nell'indice già fissato e assegna ciascun campione al centro di campo più vicino fra le tessere che lo coprono. Usa soltanto valori MDW finiti e invariati nel prodotto con sorgenti stellari rimosse. Il fascio WHAM è approssimato con un disco uniforme. La conversione astrometrica usa il sistema di coordinate dichiarato da ciascun FITS, con controllo di andata e ritorno entro 0,01 secondi d'arco. Astropy completa le date MJD dai campi DATE nelle intestazioni.

Con raggio 0,50°, risultano 16 puntamenti in quattro blocchi. La correlazione di Spearman è 0,900 sull'intero insieme, 0,976 negli otto puntamenti del blocco 20 e 0,643 negli otto dei tre blocchi tenuti da parte. Fra i cinque puntamenti dei blocchi tenuti da parte con fasci nominalmente disgiunti è 0,400. Riducendo il raggio a 0,45°, il valore nei tre blocchi scende a 0,595. Le mediane delle differenze nelle quattro sovrapposizioni tra tessere variano da −5,55 × 10⁻⁵ a +3,11 × 10⁻⁵ Jy. I campioni di quadratura condividono pixel e puntamenti.

Il controllo estende il confronto al di fuori del primo blocco, ma il rango peggiora con la separazione dei fasci. Rimangono da qualificare le differenze tra tessere, il continuo, la forma effettiva del fascio e una conversione assoluta. Non si attribuisce un significato inferenziale ai ranghi. Zero chiusure scientifiche. [Rilascio WHAM](https://www.astro.wisc.edu/research/research-areas/galactic-astronomy/wham/wham-sky-survey/wham-ss-data-release/)

Il progetto WHAM e il suo rilevamento H-alfa sono stati sostenuti principalmente dalla National Science Foundation.
