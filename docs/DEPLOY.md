# Putting CE Coach live (free server, paid Gemini)

Plan: one Oracle Cloud "Always Free" Linux VM, a free DuckDNS address, Caddy for free HTTPS, systemd to keep the app running.
Server cost: US$0. Only the Gemini API is paid, with a hard cap of US$5 per day (`DAILY_LIMIT_USD`).
Fallback if Oracle does not work out: run the app on your own PC and expose it with a Cloudflare Tunnel (needs a domain for a
stable address).

Not verified on a real Oracle VM yet. Run the checklist at the end and fix anything it shows.

## 1. Oracle account (about 20 minutes)
- Sign up at https://signup.cloud.oracle.com. Use an email you read, the card holder's real name, and a card you can type yourself.
  Oracle checks the card with a small temporary hold that is released again. Prepaid and virtual cards are often refused.
- The home region is chosen once and cannot be changed. Pick a region near the team that lists "Ampere A1" capacity
  (for example India West Mumbai, India South Hyderabad, or Singapore).
- Always Free limits (check the Oracle page before you rely on them): up to 4 ARM cores and 24 GB memory in total, 200 GB disk,
  and two small AMD VMs. Stay inside them and nothing is charged.
- Oracle may stop an Always Free VM that stays idle for 7 days. Using the app weekly avoids it. Upgrading the account to
  Pay As You Go is said to remove this risk while the free limits still apply; read Oracle's current rules before deciding.

## 2. Make the VM
Console -> Compute -> Instances -> Create instance.
- Image: Ubuntu 24.04 (aarch64). Shape: Ampere `VM.Standard.A1.Flex`, 2 cores, 12 GB (marked "Always Free eligible").
- Boot volume: 50 GB. Networking: give it a public IPv4 address.
- SSH keys: let Oracle generate a pair and download both files. Keep the private key safe; it is the only way in.
- "Out of capacity" error: try again later or pick another availability domain. Last resort is the small AMD shape
  `VM.Standard.E2.1.Micro` (1 GB memory, so add 2 GB of swap).
- Network -> the VM's subnet -> Security list -> add ingress rules for TCP 80 and 443 from 0.0.0.0/0 (keep 22).
- Reserve the public IP (Networking -> Reserved public IPs, free while attached) so the address never changes.

## 3. Set up the server
Connect: `ssh -i <private-key-file> ubuntu@<public-ip>`
```
sudo timedatectl set-timezone Asia/Kathmandu      # the daily cap resets at midnight on this clock
sudo apt update && sudo apt install -y python3-venv python3-pip git unattended-upgrades
# Ubuntu images on Oracle block ports with iptables; open 80 and 443 here too
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo apt install -y iptables-persistent && sudo netfilter-persistent save
# Caddy (official packages, from caddyserver.com/docs/install)
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

## 4. Install the app
```
sudo useradd -m -s /bin/bash ce && sudo -iu ce
git clone https://github.com/monkeypox7/cdr-coach.git && cd cdr-coach
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
LLM_MOCK=1 .venv/bin/python -m pytest -q -p no:cacheprovider      # the tests were written on Python 3.13; Ubuntu has 3.12
nano .env && chmod 600 .env
```
`.env` on the server (never in GitHub):
```
GEMINI_API_KEY=<key from a Google AI Studio project with billing on (paid tier)>
CE_LOGIN=on
DAILY_LIMIT_USD=5
GEMINI_MODEL_CHEAP=gemini-3.5-flash-lite
GEMINI_MODEL_MID=gemini-3.8-flash
GEMINI_MODEL_STRONG=gemini-4-carbon
PRICE_CHEAP_IN=0.30
PRICE_CHEAP_OUT=2.50
PRICE_MID_IN=1.50
PRICE_MID_OUT=7.50
PRICE_STRONG_IN=4.00
PRICE_STRONG_OUT=20.00
```
Use the paid tier key: on the free tier Google may use submitted content to improve its products. Check Google's current terms.
Keep `LLM_MOCK` empty. Also set a budget alert in Google Cloud Billing as a second guard (alerts do not stop spending; the
cap in the app does).

First account (it asks for the password twice, nothing is shown):
```
.venv/bin/python app/manage_users.py add sabin
```
More people later: `add NAME`, `passwd NAME`, `remove NAME`, `list`. Everyone signed in sees every client.

## 5. Keep it running (systemd)
As the `ubuntu` user: `sudo nano /etc/systemd/system/ce-coach.service`
```
[Unit]
Description=CE Coach
After=network.target

[Service]
User=ce
WorkingDirectory=/home/ce/cdr-coach/ui_next
ExecStart=/home/ce/cdr-coach/.venv/bin/python -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8501 --server.runOnSave false
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```
`sudo systemctl daemon-reload && sudo systemctl enable --now ce-coach` and check `systemctl status ce-coach`.
The app listens on 127.0.0.1 only, so the outside world reaches it through Caddy and the sign-in page.

## 6. Address and HTTPS
- https://www.duckdns.org: sign in, make a name such as `ce-coach-yourname`, set its IP to the reserved public IP.
- `sudo nano /etc/caddy/Caddyfile`, replace everything with:
```
ce-coach-yourname.duckdns.org {
    reverse_proxy 127.0.0.1:8501
}
```
- `sudo systemctl reload caddy`. Caddy gets a free certificate by itself. Open the address: the sign-in page must appear.
  The sign-in cookie is marked Secure automatically on https.

## 7. Backups
`deploy/backup.sh` copies the database safely and tars the client files into `~/backups`, keeping 14 days.
As user `ce`: `chmod +x ~/cdr-coach/deploy/backup.sh && crontab -e` and add
`30 2 * * * /home/ce/cdr-coach/deploy/backup.sh`.
Every week or so copy the newest files to your own PC: `scp -i <key> ubuntu@<ip>:/home/ce/backups/* .` (the `ce` user's
folder needs read access, or copy them from there as `ubuntu` with sudo). Backups hold client documents: never put them in GitHub.

## 8. Updating the app later
Push from your PC, then on the server as `ce`: `cd ~/cdr-coach && git pull && .venv/bin/pip install -r requirements.txt`
and as `ubuntu`: `sudo systemctl restart ce-coach`.

## Known limits on Linux
- Scanned PDFs: the local OCR uses Windows, so on Linux scanned pages are not recovered. Text PDFs, Word, PowerPoint and Excel work.
- The $5 cap can be passed by a few cents (one call bigger than its usual size). The day is the server's calendar day.
- Five wrong passwords lock that name for 15 minutes (so a stranger can also lock a real name for a while).
- Only people with an account get in, but there is no per-person separation: everyone sees all clients.

## Checklist before real clients
1. Address opens with a padlock and shows the sign-in page, not the app.
2. A wrong password is refused; the right one opens the app and "Gemini: $0.00 of $5.00 today" shows in the sidebar.
3. Generate one synthetic sample client from `sample_clients/` end to end and compare the cost with the sidebar figure.
4. Restart the VM once and confirm the app comes back by itself.
5. Run `deploy/backup.sh` by hand once and look inside the backup files.
