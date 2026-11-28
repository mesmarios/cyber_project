# Branch_B — Auctions & Search: αρχείο συνέχειας

Τελευταία ενημέρωση: 24/11/2026 (Europe/Athens).

## Πρωτότυπη προδιαγραφή — αυτούσια

Το [Team_Plan_Complete_pdf.pdf](reference/Team_Plan_Complete_pdf.pdf) είναι αυτούσιο αντίγραφο του PDF της ομάδας, Version 2.0, 20/11/2026, 16 σελίδες. Δεν έχει μετατραπεί, συντομευτεί ή αναδιατυπωθεί. Διαβάζουμε ολόκληρο το PDF πριν συνεχίσουμε σε νέο chat, μαζί με τα contracts και τον τρέχοντα κώδικα.

**Το παρόν README είναι καταγραφή προόδου και συνομιλιακών αποφάσεων, ΟΧΙ λέξη προς λέξη μεταγραφή ή αντικατάσταση του PDF.** Μόνο το PDF αποτελεί το αυτούσιο έγγραφο. Οι παρακάτω σημειώσεις δεν προσθέτουν απαιτήσεις του καθηγητή. Αν κάτι δεν ορίζεται ή συγκρούεται με τον κώδικα, το επισημαίνουμε πριν υλοποιήσουμε σχετική απόφαση.

## Οδηγίες χρήστη και όρια εργασίας

- Ο χρήστης αναλαμβάνει αποκλειστικά το Branch_B. Εξηγούμε στα απλά ελληνικά, με τεχνικούς όρους στα αγγλικά.
- Επιτρεπόμενοι φάκελοι: `app/modules/auctions/`, `tests/auctions/`, `pocs/auctions/`.
- Κοινά αρχεία και αρχεία άλλων modules δεν τροποποιούνται χωρίς ειδική έγκριση.
- Commit, push, merge και αλλαγή branch απαιτούν συμφωνία χρήστη. Προηγούμενη άδεια για συγκεκριμένο merge δεν είναι γενική άδεια για μελλοντικές Git ενέργειες.
- PoCs μόνο στο τοπικό Docker περιβάλλον με πλασματικά δεδομένα.
- Διατηρούμε vulnerable snapshot πριν διορθώσουμε τον ίδιο κώδικα για τη secure έκδοση. Δεν κατασκευάζουμε δύο άσχετες εφαρμογές.
- Δεν αποθηκεύουμε passwords, secret keys ή περιεχόμενο `.env` εδώ ή σε screenshots.
- Στις 24/11 ο χρήστης αποδέχθηκε ότι υπάρχουν ορισμένες αποκλίσεις του κοινόχρηστου baseline από το PDF και ενέκρινε τον βασικό λειτουργικό έλεγχο. Αυτό δεν επιτρέπει αυθαίρετες νέες αποκλίσεις. Αργότερα ζήτησε να διατηρηθεί το PDF αυστηρά λέξη προς λέξη: γι' αυτό αποθηκεύτηκε αυτούσιο και χωριστά από τις σημειώσεις.
- Η τρέχουσα εργασία είναι η τεκμηρίωση συνέχειας. Δεν έχει ξεκινήσει η υλοποίηση Auctions.

## Πώς συνεχίζουμε σε κάθε νέο chat

1. Διαβάζουμε αυτό το README και ολόκληρο το PDF αναφοράς.
2. Ελέγχουμε τρέχον branch, Git status και τυχόν νέες οδηγίες AGENTS.md. Δεν υποθέτουμε ότι η παλιά κατάσταση παραμένει ίδια.
3. Διαβάζουμε `contracts/api.md`, `app/__init__.py`, `app/core/database.py`, `app/core/security.py`, `db/schema.sql`, `db/seed.sql`, τα Compose files και τον υπάρχοντα Auctions κώδικα.
4. Ξεχωρίζουμε τι έχει γραφτεί από τι έχει πραγματικά δοκιμαστεί. Τα αποτελέσματα παρακάτω είναι ιστορική καταγραφή, όχι εγγύηση για την τρέχουσα κατάσταση.
5. Συνεχίζουμε με το επόμενο εγκεκριμένο βήμα. Δεν επαναλαμβάνουμε merges ούτε αλλάζουμε κοινά αρχεία χωρίς λόγο και εξουσιοδότηση.
6. Μετά από κάθε ολοκληρωμένο βήμα ενημερώνουμε κατάσταση, αρχεία, ελέγχους, εκκρεμότητες και επόμενο βήμα εδώ. Καταγράφουμε και αποτυχίες/περιορισμούς.

## Τι έχει ήδη γίνει

- Έγινε αρχικός έλεγχος μόνο για ανάγνωση στο commit `6d1a69f`: η εφαρμογή είχε μόνο άδεια αρχεία.
- Με έγκριση χρήστη έγινε fast-forward merge του `origin/main` στο Branch_B μέχρι `1a92bfe`: προστέθηκαν schema, seed και Compose.
- Με νέο αίτημα έγινε fetch και fast-forward merge μέχρι `4d7e293`: προστέθηκε ο κοινός Flask/Docker κορμός και το API contract.
- Δεν έγινε push. Στον τελευταίο έλεγχο το Branch_B ήταν 4 commits μπροστά από το `origin/Branch_B`. Το τοπικό `main` δεν χρειάστηκε να ενημερωθεί για τα merges από `origin/main`.
- Στις 24/11 ξεκίνησε το Docker Desktop και δημιουργήθηκε το τοπικό, ignored `.env` από το `.env.example`, με τυχαία Flask secret keys.
- Εκτελέστηκε επιτυχώς `docker compose -p student-auctions-initial up --build -d --wait`.
- Τα containers έμειναν ενεργά στο τέλος του ελέγχου. Ελέγχουμε εκ νέου πριν τα χρησιμοποιήσουμε. Δεν διαγράφηκαν volumes.

## Πραγματικά αποτελέσματα ελέγχων — 24/11/2026

| Έλεγχος | Αποτέλεσμα |
| --- | --- |
| Python syntax | Επιτυχής για 13 αρχεία, χωρίς δημιουργία bytecode |
| Compose configuration | Επιτυχής έλεγχος |
| Image build / container startup | Επιτυχής |
| MariaDB healthcheck | Healthy |
| HTTP `http://127.0.0.1:5000/health` | 200, `{"status":"ok"}` |
| Blueprint registration | `auth`, `auctions`, `bids`, `profiles` |
| Seed counts | students=7, users=4, addresses=3, auctions=3, bids=1 |
| Auction 101 | Laptop HP, public, open |
| Auction 102 | Books, public, closed |
| Auction 103 | PRIVATE_DEMO_01, is_public=0, open |
| DB connection time zone | +00:00 |
| Git πριν την προσθήκη αυτού του README/PDF | Καθαρό working tree, Branch_B ahead 4 |

Δεν έχουν δοκιμαστεί λειτουργίες Auctions, Login, Bidding, PoCs, συμπεριφορά `/health` με τη βάση εκτός λειτουργίας ή εκκίνηση του secure stack. Δεν υπάρχουν ακόμη λειτουργικά Auctions tests.

## Τρέχον κοινό contract — περιγραφή του κώδικα, όχι αυτούσιο PDF

- Factory: `app.create_app()`. Το Docker εκκινεί με `python -m flask --app app run --host=0.0.0.0`.
- Το Auctions Blueprint είναι `bp` στο `app/modules/auctions/routes.py`, με όνομα `auctions`, χωρίς URL prefix.
- DB helper: `from app.core.database import get_db`. Σύνδεση ανά application context, κλείσιμο από κοινό teardown. Default cursor επιστρέφει tuples. Το module αναλαμβάνει `commit()`/`rollback()`.
- Login helper: `from app.core.security import login_required`. Ελέγχει ύπαρξη `session["user_id"]`. Επιστρέφει redirect 302 στο `/login` αν λείπει. Δεν ελέγχει από μόνος του owner/admin ή ενεργό user.
- Session identity: ακέραιο `users.id`. Ρόλος και δικαιώματα ελέγχονται στον server.
- Template: `app/templates/base.html`, blocks `title`, `head`, `content`.
- Η εφαρμογή έχει προς το παρόν μόνο το λειτουργικό `/health` και το αυτόματο static route. Τα module Blueprints είναι placeholders.
- Επίσημο schema για το τρέχον Compose: `db/schema.sql`. Το `db/01_schema.sql` είναι ίδιο αντίγραφο στον τελευταίο έλεγχο. Το πρώτο γίνεται mount ως `/docker-entrypoint-initdb.d/01_schema.sql`.
- Υπάρχουν Flask 3.1.2 / PyMySQL 1.1.2, αντί των εκδόσεων 3.1.0 / 1.1.1 του PDF. pytest και argon2-cffi δεν έχουν προστεθεί.
- Το secure Compose είναι override πάνω στο αρχικό, με διαφορετικό project/volume, secret, cookie και προεπιλεγμένη θύρα 5001. Φορτώνει ακόμη το ίδιο SHA-1 seed. Δεν αποτελεί ολοκληρωμένη Secure Version.
- Τα ονόματα helpers/contract/CSS διαφέρουν από αυτά του PDF. Δεν τα μετονομάζουμε αυθαίρετα.
- Δεν υπάρχουν ακόμη `app/main.py`, ξεχωριστά vulnerable/secure seed files ή PoC origin service στη θύρα 8081. Το Flask ξεκινά ήδη μέσω factory χωρίς `main.py`. Το κοινό CSS και TEAM_RULES παραμένουν άδεια.

## Branch_B — λίστα εργασιών (περίληψη, ελέγχεται πάντα έναντι PDF)

- [x] List & Search: GET `/auctions`, query `q`, δημόσιες δημοπρασίες στην κανονική χρήση.
- [x] Create form: GET `/auctions/new`.
- [x] Create submission: POST `/auctions`, title/description/starting_price/ends_at, seller_id από session.
- [x] Details: GET `/auctions/<id>`, σύνδεσμος `/auctions/<id>/bids` του Branch_C.
- [x] Edit: GET/POST `/auctions/<id>/edit`, server-side seller/admin checks.
- [x] Validation και συμφωνημένα errors, αποθήκευση MariaDB, DECIMAL/UTC.
- [ ] Tests Create/Search/Edit/Owner, normal behavior και απορρίψεις. (Search tests υπάρχουν· Create/Edit επαληθεύτηκαν με test client, δεν έχουν ακόμη μόνιμο test file.)
- [x] Vulnerable SQLi Search και PoC που αποκαλύπτει PRIVATE_DEMO_01. (`pocs/auctions/poc1_sqli_search.sh`)
- [x] Vulnerable Stored XSS description και ακίνδυνο demo alert σε browser δεύτερου χρήστη. (`pocs/auctions/poc2_xss_seed.py`)
- [x] Αναπαραγώγιμα PoCs, ακριβή inputs, reset procedure. (screenshots: εκκρεμούν από τον χρήστη)
- [ ] Διατήρηση vulnerable snapshot με την εγκεκριμένη Git διαδικασία της ομάδας.
- [ ] Secure fixes στον ίδιο κώδικα: parameterized queries και Jinja escaping.
- [ ] Ίδια PoCs αποτυγχάνουν στη secure έκδοση, με διατήρηση λειτουργικότητας.
- [ ] Integration A/B/C, τεκμηρίωση αιτιών/επιπτώσεων/διορθώσεων και παραδοτέα για το report.
- [ ] Τελικό review και εγκεκριμένες Git ενέργειες.

Δεν υλοποιούμε bid logic, close/winner ή routes άλλων modules. Δεν προσθέτουμε Delete route: η αναφορά CRUD στο PDF δεν συνοδεύεται από Delete endpoint.

## Σημεία που χρειάζονται απόφαση πριν τη σχετική υλοποίηση

- Ποιος βλέπει private auction Details από απευθείας URL.
- Αν/πώς η φόρμα αλλάζει `is_public` (το schema δίνει TRUE ως default).
- Ποια edits επιτρέπονται μετά από bids ή κλείσιμο, σε συνεννόηση με C.
- Ακριβή όρια validation που δεν ορίζονται στο contract.
- Διατήρηση vulnerable snapshot και τρόπος παράδοσης του secure κώδικα· δεν εισάγουμε αυθαίρετο mode switch.
- Προσθήκη κοινών test dependencies και secure seed από την ομάδα όταν απαιτηθούν.

## Χρονοδιάγραμμα PDF (ιστορικό πλάνο, όχι απόδειξη ολοκλήρωσης)

- 25/11/2026: Create/Search/Edit/Details.
- 27/11/2026: δύο PoCs.
- 28/11/2026: Secure Search και escaping.
- 30/11/2026: tests/screenshots/τεκμηρίωση/PR.
- 01/12/2026, 23:59: τελική παράδοση ομάδας.

## Ακριβές επόμενο βήμα

Η υποδομή πέρασε τον βασικό έλεγχο. Δεν έχει γραφτεί Auctions business logic. Επόμενο βήμα ανάπτυξης, μετά την εντολή συνέχισης του χρήστη: List/Search πάνω στο υπάρχον Blueprint και στο κοινό DB helper, με σαφή vulnerable-first πορεία σύμφωνα με το PDF. Πριν αλλάξει κώδικας επιβεβαιώνουμε Git status, contracts και ότι δεν έχει προστεθεί δουλειά άλλου μέλους.

## Μήνυμα για νέο chat

> Συνεχίζουμε το CSE423 Student Auctions, Branch_B. Διάβασε πρώτα το app/modules/auctions/README.md και ολόκληρο το αυτούσιο PDF στο app/modules/auctions/reference/Team_Plan_Complete_pdf.pdf. Έλεγξε branch, Git status, contracts και υπάρχοντα κώδικα. Ξεχώρισε τις προδιαγραφές PDF από τις σημειώσεις προόδου και τις αποφάσεις της συνομιλίας. Μην κάνεις commit/push/merge ή αλλαγή branch χωρίς συμφωνία μου. Ενημέρωνε το README μετά από κάθε ολοκληρωμένο βήμα.
