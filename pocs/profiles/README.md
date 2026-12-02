# PoC — Branch_D (profiles): CSRF στο address update

- **Σημείο:** `app/modules/profiles/routes.py` → `POST /settings/address`
  (state-changing, μόνο με session cookie, **χωρίς** anti-CSRF token).
- **Attacker page:** [`csrf_attacker.html`](csrf_attacker.html), σερβίρεται από το
  ξεχωριστό PoC origin `http://127.0.0.1:8081/profiles/csrf_attacker.html`. Κάνει
  auto-submit cross-origin POST με το cookie του θύματος.
- **Εκτέλεση:** `pocs/profiles/csrf.sh` (ο `giorgos` συνδέεται κανονικά· το script
  αναπαράγει το forged POST με attacker `Origin` και χωρίς `csrf_token`).
- **Αναμενόμενο (vulnerable):** η διεύθυνση αλλάζει σε `FORGED_BY_CSRF`.
- **Αναμενόμενο (secure):** το POST απορρίπτεται, η διεύθυνση μένει ίδια.
- **Evidence:** [`evidence/csrf.log`](evidence/csrf.log), [`evidence/csrf.png`](evidence/csrf.png)
  (το screenshot δείχνει το end-to-end: browser με session του giorgos ανοίγει τη
  σελίδα του attacker στο :8081 και η διεύθυνση στο :5000 γίνεται `FORGED_BY_CSRF`).
- **Reset:** MUTATING — το script επαναφέρει αυτόματα την αρχική διεύθυνση του giorgos.

> Σημείωση SameSite: το cookie της εφαρμογής **δεν** ορίζει ρητά `SameSite` (το
> Flask δεν το εκπέμπει με την προεπιλογή). Το PoC αποδεικνύει ότι ο endpoint
> δέχεται authenticated POST χωρίς token· το `SameSite` δεν αντικαθιστά τον
> server-side CSRF έλεγχο.
