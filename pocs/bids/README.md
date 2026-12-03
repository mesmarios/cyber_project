# PoC — bids: Broken Access Control / IDOR (secure edition)

- **Σημείο / διόρθωση:** `app/modules/bids/routes.py` → `GET /profile/<user_id>/address`
  κάνει πλέον server-side owner/role check: μόνο ο ίδιος ο χρήστης ή admin.
- **Εκτέλεση:** `pocs/bids/idor.sh` (login ως `giorgos`, id 15, ζητά το id 16).
- **Αποτέλεσμα (secure):** HTTP 404 «Address not found», καμία διαρροή PII →
  `RESULT: NOT VULNERABLE`. (Ίδιο 404 με ανύπαρκτο record, ώστε να μη γίνεται
  enumeration.)
- **Evidence:** [`evidence/idor.log`](evidence/idor.log), [`evidence/idor.png`](evidence/idor.png)
- **Reset:** δεν αλλάζει δεδομένα.

Χειροκίνητα (με cookie του giorgos → 404):
```sh
curl -i -b <giorgos-cookie> http://127.0.0.1:5000/profile/16/address
```
