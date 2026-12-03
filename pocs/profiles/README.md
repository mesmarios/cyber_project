# PoC — profiles: CSRF στο address update (secure edition)

- **Σημείο / διόρθωση:** `app/modules/profiles/routes.py` → `POST /settings/address`
  απαιτεί πλέον per-session anti-CSRF token που ενσωματώνεται στη φόρμα.
- **Attacker page:** [`csrf_attacker.html`](csrf_attacker.html), σερβίρεται από το
  ξεχωριστό PoC origin `http://127.0.0.1:8081/profiles/csrf_attacker.html`. Κάνει
  auto-submit cross-origin POST με το cookie του θύματος και **χωρίς** token.
- **Εκτέλεση:** `pocs/profiles/csrf.sh` (ο `giorgos` συνδέεται κανονικά· το script
  αναπαράγει το forged POST με attacker `Origin` και χωρίς `csrf_token`).
- **Αποτέλεσμα (secure):** το forged POST απορρίπτεται (HTTP 400) και η διεύθυνση
  μένει ίδια (`25 Example Street / Paphos / 8010`) → `RESULT: NOT VULNERABLE`.
- **Evidence:** [`evidence/csrf.log`](evidence/csrf.log), [`evidence/csrf.png`](evidence/csrf.png)
  (το screenshot δείχνει τη σελίδα settings του giorgos με τη διεύθυνση αμετάβλητη
  μετά την απόπειρα CSRF).
- **Reset:** MUTATING — το script αποθηκεύει/επαναφέρει αυτόματα την αρχική
  διεύθυνση (εδώ δεν αλλάζει, αφού το forged POST απορρίπτεται).
