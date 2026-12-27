# Putting the app on your VPS (Linux, e.g. Ubuntu)

Not tested on a server yet. Do a trial with 4 browser windows from your own computer before any Prolific run.

## 1. Copy and install
```
scp -r otree-coord USER@YOUR.SERVER:~/
ssh USER@YOUR.SERVER
cd ~/otree-coord
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
Python 3.9 to 3.12 works. Do not copy your local `.venv`, `db.sqlite3` or `__pycache__` folders.

## 2. Settings through environment variables
Create `~/otree-coord/.env` (keep it private, `chmod 600`):
```
OTREE_PRODUCTION=1
OTREE_AUTH_LEVEL=STUDY
OTREE_ADMIN_PASSWORD=choose-a-long-password
OTREE_SECRET_KEY=another-long-random-string
```
`STUDY` hides the demo page, so participants can only enter through the room link. Without `DATABASE_URL`, oTree uses a SQLite file (`db.sqlite3`), which is fine for a pilot. For larger runs use PostgreSQL (`DATABASE_URL=postgres://user:pass@localhost/otree`).

## 3. Run it as a service
`/etc/systemd/system/otree.service`:
```
[Unit]
Description=oTree coordination pilot
After=network.target

[Service]
User=USER
WorkingDirectory=/home/USER/otree-coord
EnvironmentFile=/home/USER/otree-coord/.env
ExecStart=/home/USER/otree-coord/.venv/bin/otree prodserver 8000
Restart=always

[Install]
WantedBy=multi-user.target
```
Then `sudo systemctl daemon-reload && sudo systemctl enable --now otree`. Check `sudo systemctl status otree` and `journalctl -u otree -f`.

## 4. HTTPS and websockets
Prolific participants need `https://`, and the waiting room needs websockets. Put a reverse proxy in front.
- Caddy (handles HTTPS and websockets by itself): `study.example.org { reverse_proxy localhost:8000 }`
- nginx: use `proxy_pass http://127.0.0.1:8000;` plus `proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade";`

Use a subdomain, so your jsPsych studies on the same server are not affected. Open only ports 80 and 443 in the firewall, not 8000.

## 5. Run a session
1. Go to `https://study.example.org`, log in as `admin`, open Sessions, create a session (`coordination` or `control`). The number of participants must be a multiple of 4 for `coordination`.
2. Use "Session-wide link" or the "Prolific link" room. Give Prolific the link with `?participant_label={{%PROLIFIC_PID%}}` added.
3. Watch the Monitor tab. Download data from Data. Back up the file before every new session.

## 6. After you change the code
Copy the files again and `sudo systemctl restart otree`. If you changed fields in the models, oTree asks you to run `otree resetdb`, which deletes all data in the database: download the data first.

## Before the first real participant
- Fill in the consent page: contact email, ethics approval number, duration (`intro/Consent.html`).
- Set `completion_code` and the bonus per point in `settings.py`.
- Run a full session with 4 windows through the real URL, with one window closed halfway, to see what the others see.
