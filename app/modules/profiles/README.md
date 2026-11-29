# Profiles module (Branch_D)

Ρυθμίσεις διεύθυνσης παράδοσης, admin dashboard και role-based access.

| Μέθοδος | Διαδρομή | Πρόσβαση | Λειτουργία |
| --- | --- | --- | --- |
| GET | `/settings` | συνδεδεμένος χρήστης | Τρέχουσα διεύθυνση και φόρμα αλλαγής |
| POST | `/settings/address` | συνδεδεμένος χρήστης | Upsert `line1`, `city`, `postal_code` για τον χρήστη του session |
| GET | `/admin` | μόνο admin | Μετρήσεις και λίστα λογαριασμών (χωρίς `password_hash`) |
| GET | `/admin/addresses` | μόνο admin | Όλες οι demo διευθύνσεις |

## Κανόνες

- Η ταυτότητα προκύπτει **μόνο** από το `session["user_id"]`. Ένα πεδίο `user_id` στη φόρμα αγνοείται.
- Μία διεύθυνση ανά χρήστη: `INSERT ... ON DUPLICATE KEY UPDATE` πάνω στο PK `addresses.user_id`.
- Ο ρόλος διαβάζεται από `users.role` στον server, σε κάθε request.
- Απαντήσεις: χωρίς login `302 → /login`, απλός user στο admin `403`, μη έγκυρα πεδία `400`.
- Γράφει μόνο τον πίνακα `addresses`. Τους `users`, `auctions` και `bids` μόνο τους διαβάζει.

## Ευπάθεια #4: CSRF

- **Vulnerable:** το `POST /settings/address` δεν ελέγχει anti-CSRF token. Δες [`pocs/profiles/`](../../../pocs/profiles/README.md).
- **Secure:** token συνδεδεμένο με το session, κρυφό πεδίο στη φόρμα και έλεγχος στον server πριν από κάθε αλλαγή.

## Tests

Μέσα στο web container, με το seed φορτωμένο:

```sh
docker compose cp tests web:/app/tests
docker compose exec web python -m unittest discover -s tests/profiles -v
```
