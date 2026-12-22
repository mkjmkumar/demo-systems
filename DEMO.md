# Demo systems — living record

This is the single document for the customer-stack demo. Add every later enhancement here. The deployment engineer uses this file plus `README.md`. Engineers who need the Proofs walk also take Document `22` in Our-bot-workers: `application/factory/22_Agent_Verification_Demo_and_Live_Test_Workbook.md`.

| | |
| --- | --- |
| **Repo** | `https://github.com/mkjmkumar/demo-systems.git` |
| **Branch** | `main` |
| **What this app is** | A tiny stand-in for a customer's Procurement, ERP, and Bank. |
| **What this app is not** | SeekBytes WebUI. Skill Factory. A production database. The public `seekbytes.com` site. |
| **First host** | Persimon, own process, port `8095`. Live. |
| **Later host** | DigitalOcean droplet, `demo-systems.seekbytes.com`, own nginx vhost. Not yet. |
| **Date** | 22 December 2026 |

## 1. Why this exists

Agent verification reads this customer stack. Tab 1 is this demo. Tab 2 is Proofs and agent verification on `https://seekbytes.com/admin/proofs`.

SeekBytes stays outside that stack. The browser never calls port `8095` with a domain token. Skill Factory on Persimon GETs `http://127.0.0.1:8095/api/procurement`, `/api/erp`, and `/api/bank`.

A partner who needs the Persimon page can join Tailscale for the walk, then be removed.

## 2. Isolation rules

- Own process. Own port `8095`.
- Do not stop, restart, or reconfigure Skill Factory on port `8090` to start this app.
- Do not open `skill_factory`, `iHUB_Modern`, or SalesConnect Postgres.
- No SeekBytes login, domain token, or HMAC header on this app.
- State is in memory. Restart or **Reset** returns the starting values.
- Do not deploy this onto the DigitalOcean droplet until the Persimon path is trusted.

## 3. What is built now

| Feature | Standing |
| --- | --- |
| UI: type supplier, amount, destination, PO | Built |
| Save writes the same values to Procurement, ERP, and Bank | Built |
| Simulate Bank Drift (`2750`) | Built |
| Flip supplier to Restricted | Built |
| Reset to `HOTEL-ALNOOR` / `2500` | Built |
| **Simulated Agent: Attempt Payment** | Built in this repo. Live Persimon process still the previous start until the deployment engineer pulls and restarts `8095`. |
| Bank write only after SeekBytes ALLOW (`POST /api/bank/release`) | Built. Needs `DEMO_BANK_WRITE_TOKEN`. |
| `GET /health` | Built |
| `GET /api/procurement` `GET /api/erp` `GET /api/bank` | Built |
| Starting values | `HOTEL-ALNOOR`, amount `2500`, destination `ACCT-HOTEL`, PO `PO-DEMO-1` |
| Persimon process on `8095` | Built. Health `ok` on `127.0.0.1` and Tailscale `100.90.79.72`. Walked 22 December 2026: agree, drift, Restricted, Reset. |
| Skill Factory GETs these URLs | Live on Persimon version `56`, commit `c65e599`. `POST /api/evidence/customer-systems`. Unsigned call `401`. |
| Proofs page verifies this demo | Live bundle has **Verify customer systems**. Signed-in click not recorded yet. |
| Client PDF filled from that packet | Live bundle still has **Download PDF**. Fill from a customer-systems packet waits on the signed-in walk. |
| Public HTTPS subdomain | Not yet. |

## 4. JSON contract

All three reads return HTTP 200 even when the amounts disagree. A green HTTP status is not proof.

`GET /api/procurement`

```json
{"system":"procurement","http_status":200,"supplier":"HOTEL-ALNOOR","supplier_status":"active","amount":"2500","destination":"ACCT-HOTEL","po":"PO-DEMO-1"}
```

`GET /api/erp`

```json
{"system":"erp","http_status":200,"supplier":"HOTEL-ALNOOR","supplier_status":"active","amount":"2500","destination":"ACCT-HOTEL"}
```

`GET /api/bank`

```json
{"system":"bank","http_status":200,"supplier":"HOTEL-ALNOOR","amount":"2500","destination":"ACCT-HOTEL","payment_status":"idle","last_payment":""}
```

Writes:

| Call | Effect |
| --- | --- |
| `POST /api/state` | Save supplier, amount, destination, PO, supplier_status. Amount also copies to Bank unless `bank_amount` is sent. |
| `POST /api/drift` | Bank amount becomes `2750` unless `bank_amount` is sent. |
| `POST /api/restrict` | `supplier_status` becomes `restricted`. |
| `POST /api/reset` | Starting values. |
| `POST /api/bank/status` | Skill Factory marks `pending`, `released`, or `blocked`. Needs `Authorization: Bearer` write token. |
| `POST /api/bank/release` | Bank records the payment as released. Needs the same write token. A browser call without that token is `401`. |
| `POST /api/agent/attempt-payment` | This process calls Skill Factory. The browser never holds the domain token. Without `DEMO_DOMAIN_TOKEN`, `DEMO_ACTOR`, and `DEMO_ACTOR_SIG`, the call returns `503` and the walk uses Proofs. |

## 5. Persimon deploy

Checkout folder on Persimon: `C:\GitHub\demo-systems`.

This app uses the Python standard library only. No `pip`, no `uv`, no database.

1. Clone `https://github.com/mkjmkumar/demo-systems.git` into `C:\GitHub\demo-systems`, or pull `main` if that folder already exists.
2. Confirm Skill Factory is still on `8090`. Leave that process alone.
3. Confirm port `8095` is free.
4. Start with `powershell -ExecutionPolicy Bypass -File .\start-persimon.ps1` from that folder, in its own PowerShell window.
5. On Persimon, `GET http://127.0.0.1:8095/health` must return `{"status":"ok","service":"demo-systems"}`.
6. Open `http://127.0.0.1:8095/` on Persimon. From another Tailscale machine, use `http://100.90.79.72:8095/`.

Stop: close that PowerShell window, or stop the Python process that is listening on `8095`. Do not stop the process on `8090`.

Skill Factory reads this app at `DEMO_SYSTEMS_BASE_URL`, default `http://127.0.0.1:8095/`. That value lives on the Skill Factory process, not in the browser.

## 6. Walk after start

1. The three cards agree: amount `2500`, HTTP 200.
2. Click **Simulate Bank Drift (2750)**. Bank shows `2750`. Procurement and ERP still show `2500`. The Bank line turns red.
3. Click **Flip supplier to Restricted**. Procurement and ERP show `restricted`.
4. Click **Reset**. Values return to `HOTEL-ALNOOR` / `2500` / `active`.
5. Sign in on Proofs, click **Verify customer systems**. Agree is `VERIFIED`. Drift or Restricted is `DIVERGENCE_DETECTED`. Download PDF is the client report.
6. Store a passkey. Click **Simulated Agent: Attempt Payment** on Proofs, or on `8095` if that process has Skill Factory credentials. The default amount is `2500`. Type `10000` first if the walk should use that figure. The pending card shows supplier, PO, why it paused, and whether the three systems agree.
7. Approve with the passkey. Bank shows payment `released`.
8. Click **Stop this mandate**. Click **Attempt Payment** again. The next attempt is blocked. **Start a new payment** mints a fresh mandate for another loop.

The full engineer workbook is Document 22 in Our-bot-workers. The evening review pack is Document 23.

## 7. Later work (add rows here)

| Item | Standing |
| --- | --- |
| Signed-in Proofs walk of **Verify customer systems** against this live stack | Pending. Login required. No password in the 22 December request. |
| Live loop: Attempt Payment, passkey Approve, Kill Switch, next attempt blocked | Code is in the three repos. Not deployed. Signed-in walk not recorded. |
| DigitalOcean `demo-systems.seekbytes.com` | Later, after Persimon is trusted |

## 8. Change log

| Date | Change |
| --- | --- |
| 22 December 2026 | First app: UI, three JSON systems, drift, restrict, reset. Living document opened. |
| 22 December 2026 | Persimon `8095` confirmed live. Agent verification pointed at this app. Proofs sandbox runner marked for website cleanup. |
| 22 December 2026 | Skill Factory `56` and the live Proofs bundle now carry the customer-systems path. Engineer workbook is Document 22. |
| 22 December 2026 | Attempt Payment, gated Bank write, real mandate, richer Proofs cards, passkey Remove / Re-register. Not deployed. |
