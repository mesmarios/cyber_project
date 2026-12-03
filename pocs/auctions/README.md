# PoCs — auctions: SQL Injection & Stored XSS (secure edition)

## #1 SQL Injection — `GET /auctions?q=`
- **Σημείο / διόρθωση:** `app/modules/auctions/routes.py` — το `q` περνά πλέον ως
  bound parameter (`title LIKE %s`), όχι concatenated SQL.
- **Payload:** `' OR 1=1 #`
- **Εκτέλεση:** `pocs/auctions/sqli.sh`
- **Αποτέλεσμα (secure):** το ιδιωτικό `PRIVATE_DEMO_01` παραμένει κρυφό· το
  payload αντιμετωπίζεται ως απλό κείμενο αναζήτησης → `RESULT: NOT VULNERABLE`.
- **Evidence:** [`evidence/sqli.log`](evidence/sqli.log), [`evidence/sqli.png`](evidence/sqli.png)
- **Reset:** δεν αλλάζει δεδομένα.

Χειροκίνητα (δεν επιστρέφει το private record):
```sh
curl -s -G http://127.0.0.1:5000/auctions --data-urlencode "q=' OR 1=1 #" | grep PRIVATE_DEMO_01 || echo "hidden"
```

## #3 Stored XSS — `description` στο `/auctions/<id>`
- **Σημείο / διόρθωση:** `app/modules/auctions/templates/auctions/detail.html` —
  αφαιρέθηκε το `|safe`, η περιγραφή κάνει Jinja autoescape.
- **Payload:**
  ```html
  <svg onload="document.body.insertAdjacentHTML('afterbegin','<h2 id=xss-proof>STORED_XSS_EXECUTED</h2>')"></svg>
  ```
- **Εκτέλεση:** `pocs/auctions/stored_xss.sh` (login ως `andreas`, αποθηκεύει το
  payload ως description της δημοπρασίας 101, ανοίγει το detail ως viewer).
- **Αποτέλεσμα (secure):** η περιγραφή εμφανίζεται ως αβλαβές κείμενο (`&lt;svg…`),
  ο handler δεν εκτελείται → `RESULT: NOT VULNERABLE`.
- **Evidence:** [`evidence/stored_xss.log`](evidence/stored_xss.log), [`evidence/stored_xss.png`](evidence/stored_xss.png)
- **Reset:** MUTATING — το script επαναφέρει αυτόματα την αρχική περιγραφή της 101.
