# BKL-046 · Banco combinato SCM e Qt in replica, v4

La verifica ARB della v3 ha riprodotto il disallineamento al limite. Il mittente contava soltanto il JSON e il lettore contava anche il terminatore LF. La v4 misura il frame completo prima della scrittura.

Il test usa le funzioni del mittente e del lettore effettivi. Accetta il frame da 32768 byte e rifiuta quello da 32769 byte senza scrivere. Conferma anche la lettura del fixture e il rifiuto del vecchio massimo di 65536. PlanOnly ha verificato le 25 sorgenti vincolate. Il nuovo collaudo con servizi e Qt resta subordinato al riesame e riguarda soltanto la replica.