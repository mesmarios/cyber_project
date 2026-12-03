# PoCs — Student Auctions (SECURE edition)

Πέντε αναπαραγώγιμα Proof-of-Concept για τις πέντε ευπάθειες. Τα **ίδια** scripts
τρέχουν και στην ευάλωτη και στην ασφαλή έκδοση, χωρίς καμία αλλαγή στον κώδικα
της εφαρμογής. Σε **αυτήν την ασφαλή έκδοση κάθε PoC αποτυγχάνει** και τυπώνει
`RESULT: NOT VULNERABLE`. Όλα τρέχουν τοπικά, σε πλασματικά δεδομένα.

| # | Ευπάθεια | Φάκελος / script | Mutating |
| - | -------- | ---------------- | -------- |
| 1 | SQL Injection (search) | [`auctions/sqli.sh`](auctions/sqli.sh) | όχι |
| 2 | Insecure Password Storage (SHA-1 → Argon2id) | [`auth/weak_hash.sh`](auth/weak_hash.sh) | όχι |
| 3 | Stored XSS (description) | [`auctions/stored_xss.sh`](auctions/stored_xss.sh) | ναι — auto-restore |
| 4 | Broken Access Control / IDOR | [`bids/idor.sh`](bids/idor.sh) | όχι |
| 5 | CSRF (address update) | [`profiles/csrf.sh`](profiles/csrf.sh) + [`profiles/csrf_attacker.html`](profiles/csrf_attacker.html) | ναι — auto-restore |

## Προαπαιτούμενα

Η ασφαλής έκδοση να τρέχει (δες το κεντρικό [README](../README.md)):

```sh
docker compose up --build -d
```

Αυτό σηκώνει και την υπηρεσία `poc` (attacker origin) στο `http://127.0.0.1:8081`,
που χρειάζεται το CSRF demo. Το project name είναι `student-auctions-secure`.

## Εκτέλεση

```sh
# όλα με προεπιλεγμένες τιμές (app στο :5000, project student-auctions-secure)
pocs/auctions/sqli.sh
pocs/auth/weak_hash.sh
pocs/auctions/stored_xss.sh
pocs/bids/idor.sh
pocs/profiles/csrf.sh
```

Κάθε script τυπώνει `RESULT: VULNERABLE` (exit 0) ή `RESULT: NOT VULNERABLE`
(exit 1). Στην ασφαλή έκδοση πρέπει να δεις **NOT VULNERABLE** και στα πέντε.

Παραμετροποίηση μέσω env vars: `BASE_URL` (default `http://127.0.0.1:5000`),
`COMPOSE_PROJECT` (default `student-auctions-secure`, το χρησιμοποιεί μόνο το
`weak_hash.sh` για `docker exec`), `POC_ORIGIN` (default `http://127.0.0.1:8081`).

Για δοκιμή σε άλλη εγκατάσταση (π.χ. την ευάλωτη έκδοση σε διαφορετικό port/project)
τρέξε τα **ίδια** scripts αλλάζοντας μόνο τα παραπάνω env vars, π.χ.
`BASE_URL=http://127.0.0.1:5001 COMPOSE_PROJECT=student-auctions-initial pocs/...`.

## Αποδεικτικά στοιχεία

Στον φάκελο `evidence/` κάθε module υπάρχουν captured logs (`*.log`) και
screenshots (`*.png`) από εκτέλεση των PoCs.

## Επαναφορά

Τα δύο mutating PoCs (`stored_xss.sh`, `csrf.sh`) αποθηκεύουν την αρχική τιμή και
την επαναφέρουν αυτόματα στο τέλος (ακόμη και σε σφάλμα, μέσω trap). Για πλήρη
επαναφορά όλων των demo δεδομένων:

```sh
docker compose down -v
docker compose up --build -d
```
