# PoC — Branch_A (auth): Insecure Password Storage (unsalted SHA-1)

- **Σημείο:** `app/modules/auth/routes.py` → `hash_password()` = `sha1(password)`.
- **Threat model:** διαρροή της `users` table → offline cracking. Το PoC
  προϋποθέτει εξουσιοδοτημένη τοπική ανάγνωση της βάσης (lab).
- **Εκτέλεση:** `pocs/auth/weak_hash.sh`
  1. Κάνει dump τα `username,password_hash` από τη MariaDB.
  2. Όλοι οι seed users έχουν **τον ίδιο** unsalted SHA-1 digest
     (`6b018bfa7a54ddd1bf8f6a1bdaeb107056506873`).
  3. Δοκιμάζει μια μικρή, τεκμηριωμένη λίστα υποψηφίων κωδικών offline.
  4. Βρίσκει `Student123!` και επιβεβαιώνει login.
- **Αναμενόμενο (vulnerable):** ο κωδικός ανακτάται από τον SHA-1 digest.
- **Αναμενόμενο (secure):** ο αποθηκευμένος hash είναι Argon2id (όχι 40-hex SHA-1),
  οπότε η ίδια περιορισμένη offline επίθεση **δεν** ανακτά τον κωδικό.
- **Evidence:** [`evidence/weak_hash.log`](evidence/weak_hash.log), [`evidence/weak_hash.png`](evidence/weak_hash.png)
- **Reset:** δεν αλλάζει δεδομένα.

> Σημείωση ορίου: το Argon2id δεν κάνει αδύνατη την ανάκτηση ενός αδύναμου κωδικού·
> κάνει την offline επίθεση αργή/ασύμφορη στο ίδιο περιορισμένο budget δοκιμών.
