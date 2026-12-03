# PoC — auth: Insecure Password Storage → Argon2id (secure edition)

- **Σημείο / διόρθωση:** `app/modules/auth/routes.py` → `hash_password()` /
  `verify_password()` χρησιμοποιούν **Argon2id** (`argon2-cffi`) με salt ανά κωδικό.
- **Threat model:** διαρροή της `users` table → offline cracking. Το PoC
  προϋποθέτει εξουσιοδοτημένη τοπική ανάγνωση της βάσης (lab).
- **Εκτέλεση:** `pocs/auth/weak_hash.sh`
  1. Κάνει dump τα `username,password_hash` από τη MariaDB.
  2. Ελέγχει αν ο digest είναι unsalted SHA-1 (40-hex).
- **Αποτέλεσμα (secure):** οι αποθηκευμένοι hashes είναι Argon2id (διαφορετικό
  salt ο καθένας, όχι 40-hex SHA-1), οπότε η περιορισμένη offline επίθεση **δεν**
  ανακτά τον κωδικό → `RESULT: NOT VULNERABLE`.
- **Evidence:** [`evidence/weak_hash.log`](evidence/weak_hash.log), [`evidence/weak_hash.png`](evidence/weak_hash.png)
- **Reset:** δεν αλλάζει δεδομένα.

> Σημείωση ορίου: το Argon2id δεν κάνει αδύνατη την ανάκτηση ενός αδύναμου κωδικού·
> κάνει την offline επίθεση αργή/ασύμφορη στο ίδιο περιορισμένο budget δοκιμών.
