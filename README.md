# Student Auctions (CSE423)

Μικρή πλατφόρμα φοιτητικών δημοπρασιών σε **Flask + MariaDB**, πακεταρισμένη με
**Docker Compose**. Παραδίδεται σε δύο εκδόσεις: μια **ευάλωτη** (vulnerable) με
πέντε σκόπιμες ευπάθειες και μια **ασφαλή** (secure). Οι λειτουργίες της
εφαρμογής (registration, login/logout, sessions, δημοπρασίες, αναζήτηση,
προσφορές, διευθύνσεις, ρόλοι user/admin) είναι υλοποιημένες· τα συμφωνημένα
URLs περιγράφονται στο [API contract](contracts/api.md).

> Αυτό το README αφορά την **ευάλωτη έκδοση**. Όλα τα δεδομένα είναι πλασματικά
> και προορίζονται μόνο για τοπικό περιβάλλον δοκιμών.

## Προαπαιτούμενα

- Docker Engine και Docker Compose v2 (`docker compose`, όχι `docker-compose`).
- Ελεύθερη τοπική θύρα `5000`. Η MariaDB **δεν** δημοσιεύει θύρα στον host.

## Γρήγορη εκκίνηση (καθαρό clone)

Δεν χρειάζεται καμία χειροκίνητη ρύθμιση, δημιουργία μυστικών ή εισαγωγή SQL. Από
τη ρίζα του repository:

```sh
docker compose -p student-auctions-initial up --build -d
```

Το Compose χτίζει το web image, σηκώνει τη MariaDB και αρχικοποιεί αυτόματα το
schema και το seed σε **νέο** volume. Η εφαρμογή δημιουργεί μόνη της ένα τυχαίο
Flask secret στην εκκίνηση, οπότε δεν απαιτείται `.env`.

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
- **PowerShell:**
  ```powershell
  curl.exe -i --retry 5 --retry-connrefused http://127.0.0.1:5000/health
  ```

Αναμένεται `HTTP 200` με σώμα `{"status":"ok"}`. Αν η βάση δεν είναι διαθέσιμη,
επιστρέφεται `503` με `{"status":"unavailable"}`.

## Δοκιμαστικοί λογαριασμοί (από το seed)

Όλοι οι λογαριασμοί έχουν τον ίδιο πλασματικό κωδικό: **`Student123!`**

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
docker compose -p student-auctions-initial exec -T db sh -ec '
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

## Σκόπιμες ευπάθειες (ευάλωτη έκδοση)

| # | Κατηγορία | Σημείο |
| - | --------- | ------ |
| 1 | SQL Injection | `GET /auctions?q=` — [`auctions/routes.py`](app/modules/auctions/routes.py) |
| 2 | Insecure Password Storage (unsalted SHA-1) | [`auth/routes.py`](app/modules/auth/routes.py) `hash_password` |
| 3 | Stored XSS | [`detail.html`](app/modules/auctions/templates/auctions/detail.html) (`description\|safe`) |
| 4 | Broken Access Control / IDOR | `GET /profile/<user_id>/address` — [`bids/routes.py`](app/modules/bids/routes.py) |
| 5 | CSRF | `POST /settings/address` — [`profiles/routes.py`](app/modules/profiles/routes.py) |

Τα PoC scripts, τα αποδεικτικά στοιχεία (logs + screenshots) και οι οδηγίες
εκτέλεσης βρίσκονται στο [`pocs/`](pocs/README.md). Κάθε PoC πετυχαίνει στην
ευάλωτη και αποτυγχάνει στην ασφαλή έκδοση, χωρίς αλλαγή κώδικα.

## Τερματισμός

Διατηρώντας το volume της βάσης:

```sh
docker compose -p student-auctions-initial down
```

Για πλήρη επαναφορά των demo δεδομένων σε καθαρό volume (προσοχή, διαγράφει τα
δεδομένα του project):

```sh
docker compose -p student-auctions-initial down -v
docker compose -p student-auctions-initial up --build -d
```

## Δεύτερη, ανεξάρτητη εκκίνηση (secure edition)

Η ασφαλής έκδοση τρέχει ως ξεχωριστό project, με δικό της volume, όνομα cookie
και θύρα (`5001` από προεπιλογή). Μπορεί να τρέχει παράλληλα με την ευάλωτη.
Απαιτεί έκδοση Compose που υποστηρίζει το `!override` του `compose.secure.yaml`.

```sh
docker compose -p student-auctions-secure -f compose.yaml -f compose.secure.yaml up --build -d
curl -i --retry 5 --retry-connrefused http://127.0.0.1:5001/health
```

> Στο τρέχον στάδιο και οι δύο εκδόσεις φορτώνουν το ίδιο demo seed με SHA-1. Το
> χωριστό secure seed και οι διορθώσεις των ευπαθειών είναι επόμενο στάδιο.
