# BKL-046 · Otto visite ZTF a 4″ nel campo M20

Le due nuove visite del 4 e 14 giugno 2018 sono state verificate contro le maschere native. Su 111 stelle di controllo per visita le mediane delle larghezze equivalenti ricavate dai secondi momenti troncati sono 2,630″ e 2,912″. Entrambe entrano nel confronto nominale a 4″ con gli stessi criteri di convoluzione e selezione delle sei visite di partenza.

Con almeno due visite valide per campione si ottengono 575 celle e 224 pixel SHASSA, tre in più rispetto alle sei visite. Richiedendo le stesse due visite all'interno di ciascuna cella si ottengono 216 pixel. Una singola visita per campione permetterebbe di contarne 251. Quel caso non soddisfa il requisito di ripetizione. Mancano ancora 26 pixel SHASSA con almeno due osservazioni valide per campione.

La prova riproduce esattamente il controllo precedente prima di estendere il campione. Le due repliche producono SHA-256 f5ab57522cacb5b9a8604709eba2634e3bd0a3af076df26c1fefc61267c917c5. La prova non include confronti fotometrici. Il nuovo FITS e la relativa maschera del 14 giugno sono nell'archivio H/K, con URL e impronte nel riscontro candidata-14-giugno.json. I file del 4 giugno restano nell'archivio della mappa del deficit.

Riproduzione con `python -I -S -B verifica.py <radice-fonti> <scratch> <FITS-VPHAS> <FITS-ZTF-maggio-luglio> <maschere-ZTF-maggio-luglio> <FITS-e-maschere-ZTF-giugno> <rapporto-nuovo.json>`.