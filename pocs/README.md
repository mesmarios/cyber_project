# PoCs — Student Auctions (vulnerable edition)

Πέντε αναπαραγώγιμα Proof-of-Concept για τις πέντε σκόπιμες ευπάθειες. Κάθε PoC
**πετυχαίνει** στην ευάλωτη έκδοση και **αποτυγχάνει** στην ασφαλή, χωρίς αλλαγή
στον κώδικα της εφαρμογής. Όλα τρέχουν τοπικά, σε πλασματικά δεδομένα.

| # | Ευπάθεια | Φάκελος / script | Mutating |
| - | -------- | ---------------- | -------- |
| 1 | SQL Injection (search) | [`auctions/sqli.sh`](auctions/sqli.sh) | όχι |
| 2 | Insecure Password Storage (SHA-1) | [`auth/weak_hash.sh`](auth/weak_hash.sh) | όχι |
| 3 | Stored XSS (description) | [`auctions/stored_xss.sh`](auctions/stored_xss.sh) | ναι — auto-restore |
| 4 | Broken Access Control / IDOR | [`bids/idor.sh`](bids/idor.sh) | όχι |
| 5 | CSRF (address update) | [`profiles/csrf.sh`](profiles/csrf.sh) + [`profiles/csrf_attacker.html`](profiles/csrf_attacker.html) | ναι — auto-restore |

## Προαπαιτούμενα

Η ευάλωτη έκδοση να τρέχει (δες το κεντρικό [README](../README.md)):

```sh
docker compose -p student-auctions-initial up --build -d
```

Αυτό σηκώνει και την υπηρεσία `poc` (attacker origin) στο `http://127.0.0.1:8081`,
που χρειάζεται το CSRF demo.

## Εκτέλεση

```sh
# όλα με προεπιλεγμένες τιμές (app στο :5000, project student-auctions-initial)
pocs/auctions/sqli.sh
pocs/auth/weak_hash.sh
pocs/auctions/stored_xss.sh
pocs/bids/idor.sh
pocs/profiles/csrf.sh
```

Κάθε script τυπώνει `RESULT: VULNERABLE` (exit 0) ή `RESULT: NOT VULNERABLE`
(exit 1). Παραμετροποίηση μέσω env vars: `BASE_URL` (default
`http://127.0.0.1:5000`), `COMPOSE_PROJECT` (default `student-auctions-initial`,
το χρησιμοποιεί μόνο το `weak_hash.sh` για `docker exec`), `POC_ORIGIN` (default
`http://127.0.0.1:8081`).

Για τη δοκιμή στην ασφαλή έκδοση (επόμενο στάδιο), τρέξε τα **ίδια** scripts με
`BASE_URL=http://127.0.0.1:5001` και `COMPOSE_PROJECT=student-auctions-secure`.

## Αποδεικτικά στοιχεία

Στον φάκελο `evidence/` κάθε module υπάρχουν τα captured logs (`*.log`) και
screenshots (`*.png`) από εκτέλεση στην ευάλωτη έκδοση.

## Επαναφορά

Τα δύο mutating PoCs (`stored_xss.sh`, `csrf.sh`) αποθηκεύουν την αρχική τιμή και
την επαναφέρουν αυτόματα στο τέλος (ακόμη και σε σφάλμα, μέσω trap). Για πλήρη
επαναφορά όλων των demo δεδομένων:

```sh
docker compose -p student-auctions-initial down -v
docker compose -p student-auctions-initial up --build -d
```
