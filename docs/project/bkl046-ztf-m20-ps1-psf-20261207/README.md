# BKL-046 · Risposta stellare PS1 e ZTF nel campo M20

Sulle 111 stelle del controllo astrometrico, 109 soddisfano i criteri di fotometria in PS1 e nelle quattro visite ZTF. Due sono escluse dalla maschera PS1. Il secondo avvio riproduce byte per byte il riscontro SHA-256 72c7d749f79b2cc33dda4932fb73c26c2eeb0f52f66c6522d2f3512b289567e9.

La larghezza equivalente ricavata dai secondi momenti troncati ha mediana 1,964″ in PS1 e varia da 2,683″ a 3,327″ nelle quattro visite ZTF. A 2″ la frazione di flusso ZTF racchiusa, normalizzata a 5″, è inferiore di 13,1–31,2 punti percentuali nelle mediane appaiate. La fotometria usa le maschere del survey.

In validazione per quadrante, la mediana dell'errore assoluto del modello costante per visita varia fra 0,033″ e 0,053″. Il piano spaziale riduce il P90 aggregato in tutte e quattro le visite, da 0,123–0,149″ a 0,116–0,126″, ma peggiora la mediana aggregata della visita 20180622292558. I risultati riguardano la larghezza stellare nei quadranti testati. Resta da verificare la convoluzione, comprese le ali, su stelle indipendenti e sul confronto diffuso ZTF–VPHAS+. PSF_PIXEL e FILTER_COLOR restano aperti.

Riproduzione con Python e gli ingressi identificati e vincolati nel codice. Eseguire `misura.py O:\ O:\BKL046-ZTF-M20-PS1-PSF-20261207 O:\BKL046-ZTF-M20-PS1-PSF-20261207\replica.json`. Dati di survey preesistenti. Nessuna prova PixInsight.