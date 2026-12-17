# Politica delle identità indipendenti BKL-046

Il generatore accetta due prove Ed25519 di possesso, una per ARB e una per RQ. Ogni prova lega ruolo, identità, nonce e scadenza all'indice esatto dell'installazione. Il generatore rifiuta la stessa chiave, la stessa identità o lo stesso nonce fra i due ruoli. Produce i byte della politica e l'impronta da attestare su GitHub.

L'origine delle due risposte va verificata sul canale della revisione indipendente prima di usarle nel generatore. La dimostrazione di possesso lega la risposta alla chiave pubblica, mentre l'identità nel canale stabilisce chi l'ha presentata. Il generatore tratta solo prove pubbliche. Il collaudo ha usato chiavi di prova sull'indice reale e ha verificato che il formato della politica sia accettato dal verificatore dei verdetti.
