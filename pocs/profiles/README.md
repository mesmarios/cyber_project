# PoC #4: CSRF στην αλλαγή διεύθυνσης (Branch_D · profiles)

Μόνο για το τοπικό demo με εικονικά δεδομένα.

| | |
| --- | --- |
| Στόχος | `POST /settings/address` (πεδία `line1`, `city`, `postal_code`) |
| Θύμα | `maria` (user 16), διεύθυνση seed: `20 Example Street, Limassol 3010` |
| Επιτιθέμενο origin | `http://localhost:8081` (σελίδα `csrf_poc.html`) |
| Vulnerable | Η διεύθυνση της Maria αλλάζει σε `CSRF PoC - 1 Attacker Road, Attackerville 6666` |
| Secure | Το ίδιο POST απορρίπτεται με `403` και η διεύθυνση μένει ίδια |

## Γιατί δουλεύει

Η φόρμα δεν έχει anti-CSRF token. Ο server δέχεται κάθε POST που φέρνει έγκυρο session cookie.
Τα `localhost:8081` και `localhost:5000` είναι διαφορετικά *origins*, αλλά για τα cookies είναι
*same-site* (ίδιο host). Γι' αυτό ο browser στέλνει το cookie της Maria ακόμα και με `SameSite=Lax`.

## Προϋποθέσεις

- Το πλήρες stack τρέχει στο `http://localhost:5000` και περιλαμβάνει το `/login` του Branch_A
  (main μετά το merge ή `Branch_Teliko`).
- Ένας browser (Chrome, Edge ή Firefox).
- Η σύνδεση γίνεται στο **`localhost`**, όχι στο `127.0.0.1`, για να ταιριάζει ο host του cookie με
  τη φόρμα του PoC.

## Βήματα

1. Από τη ρίζα του repo, σερβίρισε το PoC στη θύρα 8081 με **ένα** από τα δύο:

   ```sh
   # with local Python
   python -m http.server 8081 --bind 127.0.0.1 --directory pocs/profiles

   # Docker only
   docker run --rm -p 127.0.0.1:8081:8081 -v "$PWD/pocs/profiles:/poc:ro" \
     python:3.12-slim-bookworm python -m http.server 8081 --directory /poc
   ```

2. Στον browser άνοιξε `http://localhost:5000/login` και συνδέσου ως `maria` / `Student123!`.
3. Άνοιξε `http://localhost:5000/settings` και κράτα screenshot με τη διεύθυνση πριν την επίθεση.
4. Στην ίδια συνεδρία του browser άνοιξε `http://localhost:8081/csrf_poc.html`.
5. Ξαναφόρτωσε το `http://localhost:5000/settings` και κράτα screenshot.

## Αναμενόμενο αποτέλεσμα

| Έκδοση | Settings μετά το βήμα 4 |
| --- | --- |
| Vulnerable | `CSRF PoC - 1 Attacker Road, Attackerville 6666` |
| Secure | `20 Example Street, Limassol 3010`. Στο DevTools → Network το POST έχει απάντηση `403`. |

Έλεγχος στη βάση:

```sh
docker compose exec -T db sh -ec 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -u"$MARIADB_USER" "$MARIADB_DATABASE" \
  -e "SELECT user_id, line1, city, postal_code FROM addresses WHERE user_id = 16;"'
```

## Reset

Επαναφορά της διεύθυνσης της Maria χωρίς διαγραφή του volume:

```sh
docker compose exec -T db sh -ec 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -u"$MARIADB_USER" "$MARIADB_DATABASE" \
  -e "UPDATE addresses SET line1=\"20 Example Street\", city=\"Limassol\", postal_code=\"3010\" WHERE user_id = 16;"'
```

Εναλλακτικά, πλήρες reset του seed: `docker compose down -v` και μετά `docker compose up --build -d`.

## Screenshots

Στον φάκελο [`screenshots/`](screenshots/). Τραβήχτηκαν με Microsoft Edge πάνω στο ενωμένο app
(`Branch_Teliko` + profiles του Branch_D), με πραγματικό login της `maria`. Η χρωματιστή μπάρα στο κάτω
μέρος είναι σχόλιο που προστέθηκε κατά τη λήψη: URL, έκδοση και αποτέλεσμα.

| Αρχείο | Τι δείχνει |
| --- | --- |
| `vulnerable_before.png` | Η διεύθυνση της Maria πριν: `20 Example Street, Limassol 3010` |
| `vulnerable_poc_page.png` | Η σελίδα του επιτιθέμενου στο `:8081`. Το πλαστό POST πήρε **HTTP 303** |
| `vulnerable_after.png` | Η διεύθυνση άλλαξε σε `CSRF PoC - 1 Attacker Road, Attackerville 6666` |
| `secure_before.png` | Η διεύθυνση πριν, στη secure έκδοση |
| `secure_poc_page.png` | Η ίδια σελίδα. Το πλαστό POST πήρε **HTTP 403** |
| `secure_after.png` | Η διεύθυνση έμεινε `20 Example Street, Limassol 3010` |
| `admin_as_user_403.png` | Ο `giorgos` ανοίγει το `/admin` και παίρνει **403** |
| `admin_as_admin_200.png` | Ο `admin` βλέπει το dashboard (**200**) |
