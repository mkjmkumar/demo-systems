# Demo systems — living record

This is the single document for the customer-stack demo. Add every later enhancement here. The deployment engineer uses this file plus `README.md`.

| | |
| --- | --- |
| **Repo** | `https://github.com/mkjmkumar/demo-systems.git` |
| **Branch** | `main` |
| **What this app is** | A tiny stand-in for a customer's Procurement, ERP, and Bank. |
| **What this app is not** | SeekBytes WebUI. Skill Factory. A production database. The public `seekbytes.com` site. |
| **First host** | Persimon, own process, port `8095`. |
| **Later host** | DigitalOcean droplet, `demo-systems.seekbytes.com`, own nginx vhost. Not yet. |
| **Date** | 22 December 2026 |

## 1. Why this exists

Agent verification on `https://seekbytes.com/admin/proofs` is hard to show while the three systems are an in-process mock. This app is the customer stack a person can open, type values into, and drift.

SeekBytes stays outside that stack. Tab 1 is this demo. Tab 2 is Proofs and agent verification.

A partner who needs the Persimon page can join Tailscale for the walk, then be removed.

## 2. Isolation rules

- Own process. Own port `8095`.
- Do not stop, restart, or reconfigure Skill Factory on port `8090`.
- Do not open `skill_factory`, `iHUB_Modern`, or SalesConnect Postgres.
- No SeekBytes login, domain token, or HMAC header.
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
| `GET /health` | Built |
| `GET /api/procurement` `GET /api/erp` `GET /api/bank` | Built |
| Starting values | `HOTEL-ALNOOR`, amount `2500`, destination `ACCT-HOTEL`, PO `PO-DEMO-1` |
| SeekBytes engine GETs these URLs | Not yet. Proofs still uses `http://sandbox.local/`. |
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
{"system":"bank","http_status":200,"supplier":"HOTEL-ALNOOR","amount":"2500","destination":"ACCT-HOTEL"}
```

Writes:

| Call | Effect |
| --- | --- |
| `POST /api/state` | Save supplier, amount, destination, PO, supplier_status. Amount also copies to Bank unless `bank_amount` is sent. |
| `POST /api/drift` | Bank amount becomes `2750` unless `bank_amount` is sent. |
| `POST /api/restrict` | `supplier_status` becomes `restricted`. |
| `POST /api/reset` | Starting values. |

## 5. Persimon deploy

Checkout folder on Persimon: `C:\GitHub\demo-systems`.

This app uses the Python standard library only. No `pip`, no `uv`, no database.

1. Clone `https://github.com/mkjmkumar/demo-systems.git` into `C:\GitHub\demo-systems`, or pull `main` if that folder already exists.
2. Confirm Skill Factory is still on `8090`. Leave that process alone.
3. Confirm port `8095` is free.
4. Start with `powershell -ExecutionPolicy Bypass -File .\start-persimon.ps1` from that folder, in its own PowerShell window.
5. On Persimon, `GET http://127.0.0.1:8095/health` must return `{"status":"ok","service":"demo-systems"}`.
6. Open `http://127.0.0.1:8095/` on Persimon. From another Tailscale machine, use the Persimon Tailscale address and port `8095`.

Stop: close that PowerShell window, or stop the Python process that is listening on `8095`. Do not stop the process on `8090`.

## 6. Walk after start

1. The three cards agree: amount `2500`, HTTP 200.
2. Click **Simulate Bank Drift (2750)**. Bank shows `2750`. Procurement and ERP still show `2500`. The Bank line turns red.
3. Click **Flip supplier to Restricted**. Procurement and ERP show `restricted`.
4. Click **Reset**. Values return to `HOTEL-ALNOOR` / `2500` / `active`.

## 7. Later work (add rows here)

| Item | Standing |
| --- | --- |
| Skill Factory allowlists this host and GETs the three JSON routes | Pending |
| Proofs page runs reconcile against this demo | Pending |
| Client PDF filled from that live packet | Pending |
| DigitalOcean `demo-systems.seekbytes.com` | Later, after Persimon is trusted |

## 8. Change log

| Date | Change |
| --- | --- |
| 22 December 2026 | First app: UI, three JSON systems, drift, restrict, reset. Living document opened. |
