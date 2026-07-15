# Pulse — deployment guide

*"One heartbeat for every app."* Started with Windchill NA. Same pattern as CognIQ —
Python + Streamlit + SQLite, deployed on the same AWS server, no external licensing dependency.


## 1. Copy to the server

```bash
scp -r wc_monitor/ user@<aws-server>:/opt/ce-monitoring
```

## 2. Install dependencies

```bash
cd /opt/ce-monitoring
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

(Corporate TLS proxy environments: `pip install pip-system-certs` first if you hit
SSL verification errors, same as with the CognIQ setup.)

## 3. Configure alerting (both channels, per your choice)

Set these as environment variables (e.g. in `/etc/environment`, a systemd
`EnvironmentFile`, or a `.env` loaded before launch) — **do not** hardcode
secrets into `config.py`:

```bash
export CE_MON_TEAMS_WEBHOOK="https://outlook.office.com/webhook/..."
export CE_MON_SMTP_HOST="smtp.yourdomain.com"
export CE_MON_SMTP_PORT="587"
export CE_MON_SMTP_USER="alerts@yourdomain.com"
export CE_MON_SMTP_PASSWORD="..."
export CE_MON_ALERT_FROM="alerts@yourdomain.com"
export CE_MON_ALERT_TO="makarand.jambagi@cognizant.com,siddharth.illendula@cognizant.com"
```

To get a Teams webhook URL: in the target Teams channel →
**Connectors** (or **Workflows** on newer tenants) → **Incoming Webhook** → name it,
copy the URL.

If these are left blank, the app still works — it just logs "not configured"
in place of a send confirmation, so the pilot can run before alerting is wired up.

## 4. Choose a port (separate from CognIQ)

```bash
streamlit run app.py --server.port 8502 --server.address 0.0.0.0
```

If CognIQ is already running on 8501, use 8502 (or whatever's free) here so
both stay up side by side on the same box.

## 5. Run as a background service (recommended)

Create `/etc/systemd/system/ce-monitoring.service`:

```ini
[Unit]
Description=CE Application Monitoring Dashboard
After=network.target

[Service]
User=<service-user>
WorkingDirectory=/opt/ce-monitoring
EnvironmentFile=/opt/ce-monitoring/.env
ExecStart=/opt/ce-monitoring/venv/bin/streamlit run app.py --server.port 8502 --server.address 0.0.0.0
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ce-monitoring
```

## 6. Data & backup

The whole app state lives in one file: `monitoring.db` (SQLite), path set by
`CE_MON_DB_PATH`. Back it up the same way you'd back up the CognIQ index files —
a daily copy to a shared drive or S3 bucket is enough for this data volume.

## 7. First login

On first run, a bootstrap admin account is created automatically:
- Username: `admin` (or `CE_MON_ADMIN_USER` if you set it)
- Password: `changeme123` (or `CE_MON_ADMIN_PASSWORD` if you set it)

Log in on the **Submit check** page (or any Admin page) with this account, then:
1. Go to **Admin: users** and either create real named accounts for your team,
   or let people self-register via Sign up (they'll land as `submitter`;
   promote them to `admin` from this page if needed).
2. Consider changing the bootstrap admin's password by creating a new named
   admin account and deactivating `admin` once you have one you trust.

Set `CE_MON_ADMIN_USER` / `CE_MON_ADMIN_PASSWORD` as environment variables
*before* the very first run if you want to pick your own bootstrap credentials
instead of the defaults above.

## 8. Onboarding the remaining apps — now done entirely from the UI

Seeburger, ThingWorx, and Polarion (or anything else) no longer need a
`config.py` edit or a restart. As an admin:

1. Go to **Admin: apps** → **Add a new app**.
2. Give it a name and a short app ID.
3. Pick its cadence:
   - **Fixed shift times** — add one row per check time (e.g. Morning/07:30,
     Afternoon/15:30, Night/22:30 for something like Windchill, or a single
     row for a once-a-day app like TWX or Polarion).
   - **Regular interval** — for something genuinely hourly like Seeburger,
     just set "check every N minutes" (60 for hourly) and a grace period;
     the 24 daily slots are generated automatically, nothing to hand-type.
4. Go to **Admin: checklist**, pick the new app, and upload its checklist
   Excel (Task/Activity/Navigation columns).

That's the whole flow — Submit check, Dashboard, Escalations, and Weekly
export all pick up the new app immediately, since every query already reads
cadence and checklist from the database rather than from code.

## 9. Who can access what

- **Open to everyone, no login**: Shift roster, Dashboard, Escalations, Weekly export
- **Needs any account**: Submit check
- **Needs an admin account**: Admin: roster, Admin: checklist, Admin: apps, Admin: users
