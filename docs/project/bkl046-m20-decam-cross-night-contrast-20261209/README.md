# BKL-046 — ripetibilità del contrasto locale DECam sul centro di M20

Il protocollo è stato fissato prima dell'esecuzione (SHA-256 41f83ae467c05460e7d07ac9a67a419fe3a1f5e477bc9fd59e423c9f4640618f). Le coppie sono formate tra notti distinte usando le nove immagini DECam InstCal già verificate e le relative maschere. Ogni misura usa la mediana dei nove campioni centrali meno la mediana di un anello a 8″ e 12″. I campioni dell'anello hanno le stesse coordinate celesti in entrambe le immagini della coppia, con DQ zero, almeno 24 angoli comuni per raggio e almeno quattro per quadrante. La riscalatura nominale usa MAGZERO relativo a 30 mag, senza dividere di nuovo per la durata. [Controllo InstCal](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/dffef60238a7c370bf4a38d272c78cf32db76cc9) · [Convenzione MAGZERO di NOIRLab](https://datalab.noirlab.edu/help/index.php?qa=1767&qa_1=decam-photometry-for-skysub-image-products)

| Esclusione ZTF | Punti con almeno una coppia | Coppie per punto sommate | Mediana e P90 della differenza assoluta | Punti con almeno un cambio di segno |
| --- | ---: | ---: | ---: | ---: |
| Saturazione | 19/40 | 340 | 74,23 / 920,68 | 3/19 |
| Alone | 52/54 | 348 | 4,98 / 11,75 | 28/52 |

Mediana e P90 sono calcolati sulle mediane per punto delle differenze assolute tra coppie. I conteggi per coppia riutilizzano esposizioni e punti vicini; non sono rettificati per correlazione e non sono usati come osservazioni indipendenti. Le differenze assolute sono in unità d'immagine riscalate allo zeropoint nominale. Il raggio, la PSF, il contributo di sorgenti o di alone nel fondo locale e un eventuale contrasto intrinseco vicino a zero influenzano le misure. Il contrasto differenziale non misura direttamente il fondo cielo assoluto.

La copertura con DQ zero è quindi un prerequisito. Il contrasto locale cambia segno in almeno una coppia per oltre metà dei punti marcati per alone che soddisfano la geometria. Prima di qualificare un riferimento servono un controllo PSF, una stima del fondo e un budget di incertezza. I due JSON risultano identici byte per byte. Zero avvii nativi e zero chiusure scientifiche.