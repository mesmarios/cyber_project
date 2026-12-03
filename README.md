# Student Auctions — Secure Edition (CSE423)

Μικρή πλατφόρμα φοιτητικών δημοπρασιών σε **Flask + MariaDB**, πακεταρισμένη με
**Docker Compose**. Αυτό το πακέτο είναι η **ασφαλής (secure) έκδοση**: ο ίδιος
κώδικας της ευάλωτης εφαρμογής, στον οποίο έχουν **διορθωθεί στη ρίζα και οι
πέντε σκόπιμες ευπάθειες**, διατηρώντας αυτούσια τη λειτουργικότητα
(registration, login/logout, sessions, δημοπρασίες, αναζήτηση, προσφορές,
διευθύνσεις, ρόλοι user/admin). Τα συμφωνημένα URLs περιγράφονται στο
[API contract](contracts/api.md).

> Όλα τα δεδομένα είναι πλασματικά και προορίζονται μόνο για τοπικό περιβάλλον
> δοκιμών.

## Προαπαιτούμενα

- Docker Engine και Docker Compose v2 (`docker compose`, όχι `docker-compose`).
- Ο Docker daemon να τρέχει — άνοιξε το **Docker Desktop** πριν τις εντολές.
- Ελεύθερες τοπικές θύρες `5000` (web) και `8081` (attacker origin του CSRF PoC).
  Η MariaDB **δεν** δημοσιεύει θύρα στον host.

## Γρήγορη εκκίνηση (καθαρό clone)

Δεν χρειάζεται καμία χειροκίνητη ρύθμιση, δημιουργία μυστικών ή εισαγωγή SQL. Από
τη ρίζα του πακέτου:

```sh
docker compose up --build -d
```

Το Compose χτίζει το web image, σηκώνει τη MariaDB και αρχικοποιεί αυτόματα το
schema και το seed σε **νέο** volume. Η εφαρμογή δημιουργεί μόνη της ένα τυχαίο
Flask secret στην εκκίνηση, οπότε δεν απαιτείται `.env`. Το project name είναι
`student-auctions-secure`.

Άνοιξε την εφαρμογή στο **http://127.0.0.1:5000/** (ανακατευθύνει στο
`/auctions`). Η σελίδα σύνδεσης είναι το **http://127.0.0.1:5000/login**. Σηκώνεται
επίσης το attacker origin του CSRF PoC στο **http://127.0.0.1:8081** (loopback).

### Προαιρετικές ρυθμίσεις μέσω `.env`

Μόνο αν θέλεις να αλλάξεις κάτι (π.χ. τη θύρα ή να καρφώσεις σταθερό secret ώστε
τα sessions να επιβιώνουν σε restart), αντίγραψε το παράδειγμα και επεξεργάσου το:

- **macOS/Linux:** `cp .env.example .env`
- **PowerShell:** `Copy-Item .env.example .env`

Οι τιμές του `.env` υπερισχύουν των ενσωματωμένων demo defaults. Αν αφήσεις το
`FLASK_SECRET_KEY` κενό, παράγεται τυχαίο κλειδί σε κάθε εκκίνηση.

## Έλεγχος υγείας

- **macOS/Linux:**
  ```sh
  curl -i --retry 5 --retry-connrefused http://127.0.0.1:5000/health
  ```
- **Windows / PowerShell:**
  ```powershell
  curl.exe -i --retry 5 --retry-connrefused http://127.0.0.1:5000/health
  ```

Αναμένεται `HTTP 200` με σώμα `{"status":"ok"}`. Αν η βάση δεν είναι διαθέσιμη,
επιστρέφεται `503` με `{"status":"unavailable"}`.

## Δοκιμαστικοί λογαριασμοί (από το seed)

Όλοι οι λογαριασμοί έχουν τον ίδιο πλασματικό κωδικό: **`Student123!`**
Στην ασφαλή έκδοση αποθηκεύεται ως **salted Argon2id** (όχι SHA-1).

| Username  | Ρόλος | Σημειώσεις |
| --------- | ----- | ---------- |
| `admin`   | admin | Πρόσβαση στο `/admin` και `/admin/addresses`. |
| `giorgos` | user  | Διεύθυνση: Paphos. Χρησιμοποιείται ως attacker στο IDOR demo (user 15). |
| `maria`   | user  | Διεύθυνση: Limassol. Θύμα στα IDOR/CSRF demos (user 16). |
| `andreas` | user  | Πωλητής της δημόσιας δημοπρασίας «Laptop HP» (user 17). |

Δοκιμαστικά δεδομένα: δημοπρασία `101` (Laptop HP, δημόσια/ανοιχτή), `102`
(Books, κλειστή, νικητής ο giorgos), `103` (`PRIVATE_DEMO_01`, ιδιωτική — στόχος
του SQL Injection demo). Υπάρχουν επίσης τα Student IDs `20260018/19/20` χωρίς
λογαριασμό, για δοκιμή εγγραφής.

### Επιβεβαίωση του seed (προαιρετικό)

Σε νέο volume, οι μετρήσεις πρέπει να είναι `7, 4, 3, 3, 1`:

```sh
docker compose exec -T db sh -ec '
  export MYSQL_PWD="$MARIADB_PASSWORD"
  exec mariadb --user="$MARIADB_USER" --database="$MARIADB_DATABASE" --execute="
    SELECT
      (SELECT COUNT(*) FROM students)  AS students,
      (SELECT COUNT(*) FROM users)     AS users,
      (SELECT COUNT(*) FROM addresses) AS addresses,
      (SELECT COUNT(*) FROM auctions)  AS auctions,
      (SELECT COUNT(*) FROM bids)      AS bids;"
'
```

## Οι πέντε ευπάθειες και οι διορθώσεις τους

| # | Κατηγορία | Σημείο | Διόρθωση στη ρίζα |
| - | --------- | ------ | ----------------- |
| 1 | SQL Injection | `GET /auctions?q=` — [`auctions/routes.py`](app/modules/auctions/routes.py) | Το search term περνά ως **bound parameter** (`LIKE %s`), όχι ως concatenated SQL. |
| 2 | Insecure Password Storage | [`auth/routes.py`](app/modules/auth/routes.py) | **Argon2id** με salt ανά κωδικό (αντί unsalted SHA-1), μέσω `argon2-cffi`. |
| 3 | Stored XSS | [`detail.html`](app/modules/auctions/templates/auctions/detail.html) | Αφαιρέθηκε το `\|safe`· η περιγραφή κάνει **Jinja autoescape** (inert text). |
| 4 | Broken Access Control / IDOR | `GET /profile/<user_id>/address` — [`bids/routes.py`](app/modules/bids/routes.py) | **Server-side owner/role check**: μόνο ο ιδιοκτήτης ή admin· αλλιώς 404. |
| 5 | CSRF | `POST /settings/address` — [`profiles/routes.py`](app/modules/profiles/routes.py) | **Per-session CSRF token** στη φόρμα, υποχρεωτικό στο POST. |

Τα PoC scripts, τα αποδεικτικά στοιχεία (logs + screenshots) και οι οδηγίες
εκτέλεσης βρίσκονται στο [`pocs/`](pocs/README.md). Σε αυτήν την ασφαλή έκδοση
**κάθε PoC αποτυγχάνει** (`RESULT: NOT VULNERABLE`), χωρίς καμία αλλαγή στον
κώδικα της εφαρμογής.

### Γρήγορη εκτέλεση όλων των PoCs

```sh
pocs/auctions/sqli.sh
pocs/auth/weak_hash.sh
pocs/auctions/stored_xss.sh
pocs/bids/idor.sh
pocs/profiles/csrf.sh
```

## Τερματισμός

Διατηρώντας το volume της βάσης:

```sh
docker compose down
```

Για πλήρη επαναφορά των demo δεδομένων σε καθαρό volume (προσοχή, διαγράφει τα
δεδομένα του project):

```sh
docker compose down -v
docker compose up --build -d
```
