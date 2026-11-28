# Branch_B PoCs — Auctions & Search

Two vulnerabilities owned by Branch_B. Both are demonstrated on the **local
Docker demo only**, with fictional data.

Base URL: `http://127.0.0.1:5000`
Reset everything to the clean seed at any time:

```bash
docker compose -p student-auctions-initial down -v
docker compose -p student-auctions-initial up --build -d --wait
```

---

## PoC #1 — SQL Injection (search)

- **Where:** `GET /auctions?q=...` (the search box).
- **Cause:** the search term is concatenated into the SQL string, so it can
  change the `WHERE` clause and bypass the `is_public = TRUE` filter.
- **Target:** the hidden listing `PRIVATE_DEMO_01` (auction id 103).
- **No login required.**

Payload (typed into the search box, or via curl):

```
' OR 1=1 #
```

Run the script:

```bash
bash pocs/auctions/poc1_sqli_search.sh
```

| Version | Result |
| --- | --- |
| Vulnerable | search returns auction 103 / `PRIVATE_DEMO_01` |
| Secure | hidden item never appears |

Screenshots to capture: `sqli_vulnerable.png`, `sqli_secure.png`.

---

## PoC #2 — Stored XSS (description)

- **Where:** `GET /auctions/<id>` (auction detail page).
- **Cause:** the stored description is rendered as raw HTML (`|safe`), so saved
  `<script>` runs in the viewer's browser.
- **Payload:** `<script>alert("XSS by giorgos")</script>`

Store the payload (writes to the running demo DB as seeded user `giorgos`):

```bash
docker exec -i student-auctions-initial-web-1 \
    python - < pocs/auctions/poc2_xss_seed.py
```

The script prints an auction URL. Open it in a browser.

| Version | Result |
| --- | --- |
| Vulnerable | a JavaScript `alert` box appears |
| Secure | the description is shown as escaped text, no alert |

Screenshots to capture: `xss_vulnerable.png`, `xss_secure.png`.

> Note: once Branch_A's `/login` is merged, the same demo can be reproduced
> fully through the browser (giorgos logs in, creates the listing; a second
> user opens it). The script above only mocks that login so the PoC is already
> reproducible today.
