# BKL-046, disponibilità della sonda MARS/ZTF R3 su DSG-Shared

Una replica del congelatore ha riletto i 58 file del pacchetto R3, il binario PixInsight, il manifest e il coordinatore R4 e i FITS originali. Soggetto, impronte e corpo da firmare per ARB coincidono con gli originali. La lettura della PR #659 non ha rilevato l'attestazione operativa del soggetto. Il riscontro SCM elenca lo stato dei servizi preesistenti. PixInsight era chiuso.

La misura di capacità usa il controllore del piano v9 completo, riletto da 97 file con impronta esatta. Nei cinque campioni a riposo il margine minimo su O: è stato di 142.569.472 byte oltre 698.503.168 byte richiesti per gli artefatti tracciati. Il riscontro precedente riportava un deficit di 361.033.728 byte alla medesima soglia. RAM disponibile, commit e spazio sul volume K: superano i minimi del piano nei cinque campioni. Il calcolo usa le radici dei volumi e non tocca i record R4.

Il controllo fotografa la capacità a riposo del piano v9 completo. La sonda R3 resta limitata all'orientamento in sola lettura. I temporanei interni e il picco di PixInsight sotto carico restano da misurare durante una prova ammessa. Le firme operative e l'ammissione rimangono prerequisiti.

[Attestazione del soggetto](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)
