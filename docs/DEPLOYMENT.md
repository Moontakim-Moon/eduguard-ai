# Deployment guide (free): PythonAnywhere

EduGuard AI runs on PythonAnywhere's free **Beginner** account. It costs nothing and needs no payment card. The site gets an HTTPS address like `https://YOUR_USERNAME.pythonanywhere.com`.

## Why PythonAnywhere

| Need | PythonAnywhere free | Render free (rejected) |
|---|---|---|
| Python web app | Yes (WSGI / Flask) | Yes |
| Data survives restarts | **Yes**: persistent 512 MB disk, so SQLite works | No: local files are lost on restart, and free Postgres databases are deleted |
| Payment card | Not required | Not required |
| Always reachable | Yes (must be renewed monthly with one click) | Sleeps after 15 minutes idle, then takes about a minute to wake |

## Free-tier limits

- 1 web app, 1 worker, **100 CPU-seconds per day** (a prediction takes well under 10 ms).
- **512 MB disk** (the app plus a large database fits easily).
- The web app **expires after 1 month** unless you click **"Run until 1 month from today"** on the Web tab. Your data is not deleted.
- **Restricted outbound internet**: e-mail sending is not available, so password recovery uses recovery codes.
- Free domain only: `YOUR_USERNAME.pythonanywhere.com`.

## One-time setup (about 15 minutes)

1. **Create the account.** Go to <https://www.pythonanywhere.com/pricing/>, choose **Create a Beginner account** and confirm your e-mail. You will choose your own username and password; nobody else needs them.

2. **Open a Bash console.** Dashboard → **Consoles** → **Bash**.

3. **Download the code** (use your repository URL):
   ```bash
   git clone https://github.com/YOUR_GITHUB_USERNAME/eduguard-ai.git
   cd eduguard-ai
   ```

4. **Create a virtual environment and install** (Flask, NumPy and openpyxl only):
   ```bash
   python3.12 -m venv ~/.virtualenvs/eduguard
   source ~/.virtualenvs/eduguard/bin/activate
   pip install -r requirements.txt
   ```

5. **Create the `.env` file** with a fresh secret key (copy all five lines at once):
   ```bash
   cat > .env <<EOF
   SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
   EDUGUARD_ENV=production
   DATABASE_PATH=instance/eduguard.sqlite3
   EOF
   ```
   The secret stays on the server. Do not paste it anywhere else.

6. **Create the database:**
   ```bash
   flask --app wsgi init-db
   ```

7. **Create the web app.** Dashboard → **Web** → **Add a new web app** → *Next* → **Manual configuration** (not "Flask") → **Python 3.12** → *Next*.

8. **Configure it** on the Web tab:
   - **Source code:** `/home/YOUR_USERNAME/eduguard-ai`
   - **Working directory:** `/home/YOUR_USERNAME/eduguard-ai`
   - **Virtualenv:** `/home/YOUR_USERNAME/.virtualenvs/eduguard`
   - **WSGI configuration file:** click the link, delete everything, and paste the contents of `scripts/pythonanywhere_wsgi.py` with your username filled in.
   - **Static files:** URL `/static/` → Directory `/home/YOUR_USERNAME/eduguard-ai/app/static/`
   - **Force HTTPS:** turn **on**.

9. Click **Reload**, then open `https://YOUR_USERNAME.pythonanywhere.com`. Check `https://YOUR_USERNAME.pythonanywhere.com/health`, which should return `{"status": "ok", ...}`.

10. **Make your own account an administrator.** Sign up on the live site, then in the Bash console:
    ```bash
    cd ~/eduguard-ai && source ~/.virtualenvs/eduguard/bin/activate
    flask --app wsgi set-role you@example.com admin
    ```

## Updating the live site

```bash
cd ~/eduguard-ai
git pull
source ~/.virtualenvs/eduguard/bin/activate
pip install -r requirements.txt     # needed when requirements change (openpyxl was added for Excel uploads)
flask --app wsgi init-db            # applies any new migrations (safe to repeat)
```
Then click **Reload** on the Web tab.

## Backups

```bash
cd ~/eduguard-ai && source ~/.virtualenvs/eduguard/bin/activate
python scripts/backup_db.py
```
Download the file from **Files → eduguard-ai/backups/**. To restore, stop the web app, copy a backup over `instance/eduguard.sqlite3`, and reload.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Something went wrong" page | Web tab → **Error log**. Most often a typo in the WSGI file path or a missing `.env`. |
| `RuntimeError: SECRET_KEY must be set` | Step 5 was skipped, or `.env` is not in the project folder. |
| Page has no styling | Check the static files mapping in step 8. |
| Site shows "This site has expired" | Web tab → **Run until 1 month from today**. |

## Smoke test after deployment

1. Open the site in a private window and create an account. Save the recovery code.
2. Create an assessment, add an action, then reload the page. Everything should still be there.
3. Sign out and sign in again. The data is still there.
4. Create a second account in another browser and confirm that it cannot open the first account's assessment URL (you get a 404 page).
5. Switch to বাংলা and to dark mode, and check that the choice is remembered after signing in again.
