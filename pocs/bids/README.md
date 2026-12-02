# PoC — Branch_C (bids): Broken Access Control / IDOR

- **Σημείο:** `app/modules/bids/routes.py` → `GET /profile/<user_id>/address`
  (απαιτεί login αλλά **δεν** ελέγχει ιδιοκτησία/ρόλο).
- **Εκτέλεση:** `pocs/bids/idor.sh` (login ως `giorgos`, id 15, ζητά το id 16).
- **Αναμενόμενο (vulnerable):** HTTP 200 και εμφάνιση της διεύθυνσης της `maria`
  (user 16) — διαρροή PII.
- **Αναμενόμενο (secure):** 403/404, καμία διαρροή.
- **Evidence:** [`evidence/idor.log`](evidence/idor.log), [`evidence/idor.png`](evidence/idor.png)
- **Reset:** δεν αλλάζει δεδομένα.

Χειροκίνητα (με cookie του giorgos):
```sh
curl -i -b <giorgos-cookie> http://127.0.0.1:5000/profile/16/address
```
