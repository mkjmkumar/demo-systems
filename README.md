# demo-systems

Customer-stack demo for SeekBytes Agent verification. Procurement, ERP, and Bank. Own process. No database.

The living record, including later features, is [`DEMO.md`](./DEMO.md). Hand that file to the deployment engineer with this README.

## Requirements

- Python 3.12 or newer
- No pip packages
- Port `8095` free
- Do not use port `8090` (Skill Factory)

## Run on Persimon

Checkout: `C:\GitHub\demo-systems`

First clone, if the folder is not there yet:

```powershell
git clone https://github.com/mkjmkumar/demo-systems.git C:\GitHub\demo-systems
cd C:\GitHub\demo-systems
powershell -ExecutionPolicy Bypass -File .\start-persimon.ps1
```

Later starts:

```powershell
cd C:\GitHub\demo-systems
git pull origin main
powershell -ExecutionPolicy Bypass -File .\start-persimon.ps1
```

Leave that window open. In a second window:

```powershell
Invoke-RestMethod http://127.0.0.1:8095/health
```

Expected: `status` = `ok`, `service` = `demo-systems`.

Open `http://127.0.0.1:8095/` on Persimon.

Do not restart Skill Factory to start this app.

The **Simulated Agent: Attempt Payment** button on this page calls Skill Factory from this process. Set `DEMO_DOMAIN_TOKEN`, `DEMO_ACTOR`, and `DEMO_ACTOR_SIG` only in that process environment. Do not put those values in the HTML. If they are empty, use the same button on Proofs after sign-in.

## Run on this Mac

```bash
cd /Users/user/Desktop/C-DRIVE/GIT-Repos/demo-systems
./start.sh
```

Open `http://127.0.0.1:8095/`.

## Tests

```bash
python -m pytest -q test_demo_systems.py
```

If `pytest` is not installed, the same file can be run from the Skill Factory environment:

```bash
uv run pytest -q /path/to/demo-systems/test_demo_systems.py
```

## Stop

Stop the Python process that is listening on `8095`. Leave port `8090` running.
