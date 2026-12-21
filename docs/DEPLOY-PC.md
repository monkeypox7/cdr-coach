# Live from your own Windows PC (free, no card): Tailscale Funnel

Use this when no free cloud server works for you (see docs/DEPLOY.md for the cloud version). The app runs on your PC. Tailscale
Funnel gives it a public HTTPS address such as `https://<pc-name>.<tailnet-name>.ts.net`. Anyone with that address sees the
sign-in page; only people with an account get further. Cost: US$0 for the server, Gemini stays capped at US$5/day.

## What you give up
- The PC must be ON, awake and online whenever someone needs the app. PC off or sleeping = the site is down.
- Home internet speed limits uploads and downloads. Tailscale says Funnel traffic has bandwidth limits it does not publish,
  and Funnel is still in beta. Fine for a small team; do not count on it for heavy use.
- The address cannot be a custom name on the free plan, and the last part (`.ts.net`) is fixed.
- Windows has the local OCR, so scanned PDFs work here (they do not on a Linux server).
- Client files live on this PC: back up the `data` folder (see the end).

## One-time setup
1. Install Tailscale for Windows (tailscale.com/download) and sign in. In the Tailscale admin console turn on **MagicDNS** and
   **HTTPS certificates**.
2. Make the first account (asks for the password twice): `users.bat add sabin`. More people later: `add`, `passwd`, `remove`, `list`.
3. Check `.env` has `CE_LOGIN=on` (or no CE_LOGIN line at all), `DAILY_LIMIT_USD=5` and your paid-tier `GEMINI_API_KEY`.
4. Stop the PC from sleeping while plugged in: Settings -> System -> Power -> Sleep: Never (or run `powercfg /change standby-timeout-ac 0`).
5. Start the app in live mode: double-click `deploy\start-live.bat` (leave the window open).
6. In a second terminal: `tailscale funnel --bg 8501`. The first time it prints a link to allow Funnel for your tailnet; open it
   and accept. Then `tailscale funnel status` shows your public address.
7. Open that address from your phone on mobile data (not your home Wi-Fi). The sign-in page must appear, with a padlock.

## Start by itself after a restart
- Task Scheduler -> Create Task: trigger "At log on", action "Start a program" = `deploy\start-live.bat` (full path), "Run only when
  user is logged on" is fine. Tailscale itself starts with Windows. `funnel --bg` keeps its setting across restarts.
- Windows updates restart the PC: set Active hours so they do not restart in the working day.

## Checklist before real clients
1. The public address shows the sign-in page, not the app. A wrong password is refused.
2. After signing in, the sidebar shows "Gemini: $0.00 of $5.00 today".
3. Generate one synthetic sample client from `sample_clients/` and compare the cost with the sidebar figure.
4. Restart the PC once and confirm the app and the address come back without touching anything.
5. Copy the `data` folder to another drive or cloud storage you own (never to GitHub: it holds client documents).

## Switching to a cloud server later
Nothing is locked in. Copy the `data` folder and `.env` to the new server and follow docs/DEPLOY.md from section 3.
