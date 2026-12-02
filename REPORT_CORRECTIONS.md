# Διορθώσεις για το `webappvulnerable_DIORTHOMENO.pdf`

Λίστα αλλαγών για την αναθεώρηση της τεχνικής αναφοράς. Κάθε σημείο
επιβεβαιώθηκε σε live εκτέλεση της ευάλωτης έκδοσης (Docker, 2 Δεκ 2026), εκτός
αν σημειώνεται ως «ιστορικό». Δεν έχω το source (LaTeX) του PDF, οπότε οι αλλαγές
εφαρμόζονται χειροκίνητα στο έγγραφο.

## Υψηλή προτεραιότητα (ρητές απαιτήσεις)

1. **Εξώφυλλο (σελ. 1):** προσθήκη των **ονομάτων και των 4 μελών** της ομάδας
   (ο καθηγητής το απαιτεί). Σήμερα το εξώφυλλο έχει μόνο τίτλο/runtime/target/ημ/νία.

2. **PoCs (σελ. 10, ενότητα 4, βήμα 6):** η πρόταση «Τα reproducible scripts
   βρίσκονται στα pocs/ … Τα mutating PoCs επαναφέρουν αυτόματα…» ΗΤΑΝ ανακριβής
   (ο φάκελος ήταν άδειος). **Τώρα ισχύει:** υπάρχουν 5 scripts με evidence και
   auto-restore. Να επικαιροποιηθεί η διατύπωση ώστε να δείχνει στα πραγματικά
   αρχεία: `pocs/auctions/sqli.sh`, `pocs/auth/weak_hash.sh`,
   `pocs/auctions/stored_xss.sh`, `pocs/bids/idor.sh`, `pocs/profiles/csrf.sh`.

3. **Screenshots:** η αναφορά παραπέμπει σε «browser evidence/screenshots» που
   δεν υπήρχαν ως αρχεία. **Τώρα υπάρχουν** στα `pocs/<module>/evidence/*.png`
   (SQLi, Stored XSS, IDOR, CSRF end-to-end, weak-hash). Να ενσωματωθούν στο PDF.

## Τεχνικές ανακρίβειες

4. **Session cookie — SameSite (σελ. 2 executive summary & σελ. 10 «Browser
   nuance»):** η αναφορά λέει «SameSite=Lax». **Στην πράξη το cookie ΔΕΝ ορίζει
   SameSite.** Το πραγματικό header είναι:
   `Set-Cookie: student_auctions_session=…; HttpOnly; Path=/`
   (χωρίς `SameSite`, χωρίς `Secure`). Το Flask με προεπιλογή δεν εκπέμπει
   `SameSite`. Να διορθωθεί: «κανένα explicit SameSite· ο browser εφαρμόζει το
   δικό του Lax-by-default. Αυτό ενισχύει το CSRF finding». Το «Secure=False»
   είναι ουσιαστικά σωστό (δεν τίθεται).

5. **Οδηγίες εκκίνησης (σελ. 3):** το βήμα «Συμπλήρωσε FLASK_SECRET_KEY και
   SECURE_FLASK_SECRET_KEY» ΔΕΝ ισχύει πλέον. Νέα εκκίνηση:
   `docker compose -p student-auctions-initial up --build -d`
   (χωρίς `.env`, χωρίς χειροκίνητο secret — η εφαρμογή παράγει τυχαίο κλειδί).

6. **CSRF PoC origin (σελ. 2 & 9):** η αναφορά χρησιμοποιεί `127.0.0.1:8765`,
   ενώ το πλάνο/υλοποίηση ορίζει **`8081`** (υπηρεσία `poc` στο compose). Να
   ευθυγραμμιστεί σε `http://127.0.0.1:8081/profiles/csrf_attacker.html`.

## Αναφορές γραμμών κώδικα (δευτερεύον, να ελεγχθούν ένα-προς-ένα)

| Finding | Αναφορά PDF | Πραγματικό (σήμερα) |
| --- | --- | --- |
| V1 SQLi | `routes.py:114–130` | η συνένωση είναι στη **γραμμή 125** (`auctions/routes.py`) |
| V2 SHA-1 | `auth/routes.py:20–28` | ✅ σωστό (`hash_password`) |
| V3 XSS | `detail.html:123–127` | το `\|safe` είναι στη **γραμμή 127** |
| V4 IDOR | `bids/routes.py:289–311` | route 289–313, το σχόλιο ευπάθειας στη **γραμμή 310** |
| V5 CSRF | `profiles/routes.py:34–40` | ο handler φτάνει ως τη **γραμμή 80** (το 34–40 είναι decorator+σχόλιο) |

## Ιστορικά στοιχεία (από το PDF, μην αλλάξουν αν δεν ξαναελεγχθούν)
- Τα runtime αποτελέσματα, τα captured DB outputs και τα «Observed: …» της
  αναφοράς αφορούν την προηγούμενη εκτέλεση. Όπου τα επανέλεγξα (V1–V5 exploit
  success), επιβεβαιώθηκαν.
