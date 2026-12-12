# BKL-046 · Sensibilità del contrasto Hα di N11B ai kernel candidati

Il calcolo riproduce i valori allineati delle due visite. Applica i kernel candidati alla sola visita 02, in F658N, F660N o in entrambe, prima del ricampionamento e della separazione a quattro bande. Le due aperture e le cinque maschere usano lo stesso supporto in tutti i casi. La risposta spettrale e la traslazione rimangono quelle fissate nel confronto precedente.

Nessuna delle 180 combinazioni cambia il segno del contrasto della visita 02 a parità di geometria. Sul campo completo entro 5″, il contrasto di partenza è +1,311 × 10⁻¹⁵. Applicando il kernel a entrambe le bande strette, il contrasto diminuisce di 0,080–0,168 × 10⁻¹⁵, circa il 6–13%. La differenza fra visite su quell'apertura può attraversare lo zero nell'insieme dei test. Entro 3″ il segno del contrasto sul campo completo resta negativo.

La prova include anche i kernel che peggiorano il riscontro su una sorgente esclusa dal fit, dichiarati nel JSON. Questi sono scenari di sensibilità. Restano aperti la qualifica del kernel, il flusso fisico calibrato e la verifica nativa.

Per riprodurre, usare verifica.py con una directory nuova, i runtime Astropy/NumPy e SciPy e la radice dell'archivio. I riferimenti di allineamento e i kernel candidati sono riletti per impronta.