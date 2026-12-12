# Scenario IA con decisione congiuntiva

Si confrontano due obiettivi statistici nello scenario illustrativo di 70 endpoint e un limite di rischio dell'1%. La prima regola formula una sola conclusione globale, che può essere positiva soltanto se tutti gli endpoint superano il rispettivo test. Se almeno un endpoint ha un rischio al limite o superiore, il falso successo globale implica il falso successo di quell'endpoint. Perciò ogni test può usare livello 0,05 per questo solo verdetto globale, anche con dipendenza fra endpoint. Per dichiarare limiti simultanei per i singoli endpoint, lo scenario precedente usa 0,05 diviso 70. [Riferimento metodologico sui test coprimari](https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/FDA/MultipleEndpoints_FinalGuidance.pdf#page=12)

La tabella indica la minima quota per endpoint nello scenario calcolato, con almeno l'80% di probabilità congiunta sotto il limite di unione, senza assumere indipendenza fra endpoint. Le unità entro ciascun endpoint restano indipendenti.

| Rischio effettivo ipotizzato | Unico verdetto congiuntivo | Limiti simultanei separati |
| --- | ---: | ---: |
| 0,10% | 913 | 2.007 |
| 0,25% | 1.818 | 3.591 |
| 0,50% | 5.539 | 10.318 |

Nel primo scenario, il limite congiuntivo consente al massimo quattro eventi su 913 unità in ciascun endpoint. La potenza congiunta conservativa è 82,68%. I candidati finali e le quote inferiori di una unità sono verificati con code binomiali esatte.

Il verdetto globale non fornisce copertura simultanea né autorizza una scelta degli endpoint dopo l'osservazione. Lo scenario non modifica i criteri Owner. Il numero di endpoint, la loro composizione e la popolazione indipendente devono essere fissati prima di valutare un campione reale. Le unità confermative accertate rimangono zero.

Per ripetere usare Python 3.12.14 e SciPy 1.16.3, passando la directory dello studio precedente e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256 b02b819aff5a4d62f4817328dbd8fedfecaf277f991a63d1401d6e221aed7f4c.
