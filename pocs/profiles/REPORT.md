# Ευπάθεια #4: Cross-Site Request Forgery (CSRF)

**Branch_D · profiles** · Στόχος: `POST /settings/address`

## 1. Περιγραφή

Ο συνδεδεμένος χρήστης αλλάζει τη διεύθυνση παράδοσης από τη σελίδα `/settings`. Η φόρμα στέλνει
`line1`, `city` και `postal_code` στο `POST /settings/address`. Ο server βρίσκει τον χρήστη από το
`session["user_id"]` και αποθηκεύει τη διεύθυνση με `INSERT ... ON DUPLICATE KEY UPDATE`.

## 2. Αιτία (vulnerable έκδοση)

Ο server δεχόταν το αίτημα με μόνη απόδειξη το session cookie. Ο browser επισυνάπτει αυτόματα το cookie
σε κάθε αίτημα προς το `localhost:5000`, ακόμα κι όταν το αίτημα ξεκινά από άλλη σελίδα. Δεν υπήρχε
κανένα στοιχείο που να αποδεικνύει ότι η υποβολή προήλθε από τη δική μας φόρμα.

Τα `localhost:8081` και `localhost:5000` είναι διαφορετικά *origins* αλλά το ίδιο *site*. Γι' αυτό το
cookie στέλνεται ακόμα και με την προεπιλογή `SameSite=Lax` των browsers.

## 3. Payload

Σελίδα [`csrf_poc.html`](csrf_poc.html) στο `http://localhost:8081`, που υποβάλλει αυτόματα:

```http
POST /settings/address HTTP/1.1
Host: localhost:5000
Origin: http://localhost:8081
Cookie: student_auctions_session=<cookie της Maria>
Content-Type: application/x-www-form-urlencoded

line1=CSRF+PoC+-+1+Attacker+Road&city=Attackerville&postal_code=6666
```

## 4. Επίπτωση

Ο επιτιθέμενος αλλάζει τη διεύθυνση παράδοσης του θύματος χωρίς να το καταλάβει. Ο πωλητής βλέπει τη
διεύθυνση του νικητή μέσω `/auctions/<id>/winner-address` (Branch_C), οπότε το αντικείμενο που κέρδισε
η Maria θα σταλεί στη διεύθυνση του επιτιθέμενου.

## 5. Διόρθωση (secure έκδοση)

Synchronizer token pattern, όλο μέσα στο module του D:

1. Το `csrf_token()` δημιουργεί ένα τυχαίο token με `secrets.token_urlsafe(32)` (256 bits) και το
   κρατά στο υπογεγραμμένο Flask session (`profiles_csrf_token`).
2. Το `/settings` το βάζει στη φόρμα ως `<input type="hidden" name="csrf_token">`.
3. Το `POST /settings/address` συγκρίνει το token της φόρμας με αυτό του session με
   `hmac.compare_digest`, **πριν** από οποιοδήποτε validation ή αλλαγή στη βάση. Αν λείπει ή διαφέρει,
   απαντά `403`.

Η σελίδα του επιτιθέμενου δεν μπορεί να διαβάσει το token. Η Same-Origin Policy δεν της επιτρέπει να
διαβάσει την απάντηση του `localhost:5000`, οπότε δεν μπορεί να το συμπεριλάβει. Η διόρθωση είναι
ριζική: δεν μπλοκάρει συγκεκριμένο payload ή origin, απαιτεί απόδειξη ότι το αίτημα προήλθε από τη
δική μας φόρμα. Η κανονική λειτουργία της φόρμας δεν αλλάζει.

Το `SameSite=Lax` μόνο του **δεν** αρκεί, όπως δείχνει το ίδιο το PoC, γιατί η επίθεση είναι same-site.

## 6. Αποτελέσματα

Το ίδιο πλαστό POST στάλθηκε μέσω HTTP με το cookie της Maria:

| Έκδοση | Απάντηση | `addresses` για user 16 μετά |
| --- | --- | --- |
| Vulnerable | `303` (redirect στο `/settings`) | `CSRF PoC - 1 Attacker Road, Attackerville, 6666` |
| Secure | `403 Forbidden` | `20 Example Street, Limassol, 3010` (αμετάβλητη) |

Τα αυτόματα tests ([`tests/profiles/test_profiles.py`](../../tests/profiles/test_profiles.py)) ελέγχουν
στη secure έκδοση ότι απορρίπτονται:
- το αίτημα χωρίς token,
- το λάθος token,
- το κενό token,
- το token από άλλο session.

Ελέγχουν επίσης ότι η κανονική υποβολή της φόρμας συνεχίζει να δουλεύει.

Screenshots: `vulnerable_before.png`, `vulnerable_after.png`, `secure_before.png`, `secure_after.png`
(βήματα στο [README](README.md)).

## 7. Υπόλοιπα στοιχεία ασφάλειας του D

- Η διεύθυνση γράφεται πάντα για τον χρήστη του session. Ένα `user_id` στη φόρμα αγνοείται.
- Τα `/admin` και `/admin/addresses` ελέγχουν το `users.role` στον server: `403` για απλό χρήστη,
  `302 → /login` χωρίς σύνδεση.
- Παραμετροποιημένα queries (`%s`) και Jinja auto-escaping σε όλη την έξοδο.
