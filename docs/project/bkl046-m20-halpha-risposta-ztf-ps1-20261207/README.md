# BKL-046 · Risposta relativa a Hα nel campo ZTF etichettato M20

Il confronto precedente sul puntamento effettivo, RA 269,8564° e Dec −24,6631°, comprende 374 celle distinte della mappa SHASSA. I residui per quadrante si associano più spesso a SHASSA in ZTF r che in PS1 r. Questa analisi verifica se il contrasto Hα rispetto al continuo previsto dalle due curve ha la stessa direzione.

Per un rivelatore a conteggio di fotoni, il contributo di una riga stretta di larghezza equivalente EW rispetto al continuo integrato in banda è EW × λ₀ T(λ₀) / ∫ λ T(λ) (λ/λ₀)^α dλ. Qui Fλ è proporzionale a λ^α. Il calcolo usa interpolazione lineare della trasmissione, integra sul supporto tabulato e controlla la convergenza raddoppiando le suddivisioni. Riscalare la trasmissione lascia invariato il coefficiente. Sono stati eseguiti due replay con JSON identici.

Con continuo piatto e Hα a 6562,8 Å, il coefficiente è 0,00067558 Å⁻¹ in ZTF e 0,00079709 Å⁻¹ in PS1. Per EW di 100 Å la riga equivale al 6,76% del continuo integrato in ZTF e al 7,97% in PS1. Il rapporto ZTF/PS1 sta tra circa 0,79 e 0,91 per α fra i tre valori −2, 0 e +2 e velocità −100, 0 e +100 km/s. Anche ai quattro punti [N II] e [S II] riportati il rapporto resta sotto uno. L'ipotesi che la correlazione morfologica più alta in ZTF derivi da una risposta Hα relativa più forte perde sostegno in questa famiglia di spettri. Restano da separare continuo spazialmente variabile, fondo diffuso e condizioni di acquisizione. Le curve SVO includono componenti diverse per i due strumenti e il calcolo usa profili di riferimento, senza una misura della risposta end-to-end delle esposizioni. Il risultato è sintetico e il criterio scientifico resta aperto.

Per ripetere il calcolo, scaricare i due VOTable come ZTF.r.xml e PS1.r.xml accanto a compare.py ed eseguire `python -I -S -B compare.py`. Il programma verifica entrambe le impronte prima di leggere le curve. I VOTable originali sono conservati nelle copie di archivio su H: e K:.

- [SVO FPS ZTF r](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Palomar%2FZTF.r) · [VOTable](https://svo2.cab.inta-csic.es/theory/fps/fps.php?ID=Palomar%2FZTF.r)
- [SVO FPS PS1 r](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=PAN-STARRS%2FPS1.r) · [VOTable](https://svo2.cab.inta-csic.es/theory/fps/fps.php?ID=PAN-STARRS%2FPS1.r)
- [Confronto sulle celle comuni](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/269eba3ff6f9e207d40ab8149bd939bd54872a18)
