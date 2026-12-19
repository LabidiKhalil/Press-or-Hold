# Run xPress locally or on a private server

Use Python 3.12. All commands start in the project root, alongside `pyproject.toml`. A build needs a local copy of the SkillCorner data. No model runs in the browser. The browser receives player names, moment details and reduced tracking coordinates, so restrict access to authorised users.

## 1. Start on Windows

If you already built the study in this checkout, skip straight to the last command. No PowerShell activation is required.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run src/app/main.py --server.address 127.0.0.1 --server.port 8511
```

Open [the workspace](http://127.0.0.1:8511/). Stop it with Ctrl+C. Without the saved outputs you will see **SAMPLE DATA, NOT RESULTS**. Use [sample mode](http://127.0.0.1:8511/?sample=1) to demonstrate the layout with fictional data at any time.

## 2. Build the study once

Install Git and Git LFS. If you have the specified checkout with tracking already downloaded, use only the last command. Use a separate sibling folder for a new checkout to avoid changing your own copy.

```powershell
git lfs install
git clone https://github.com/SkillCorner/opendata.git ../opendata
git -C ../opendata checkout 4340d274572876239c154c90bc507a9b3250a656
git -C ../opendata lfs pull
.\.venv\Scripts\python.exe scripts/build_all.py --data-dir ../opendata/data
```

The input directory must contain `matches.json` and `matches/`. A tiny tracking file is probably an LFS pointer. Run the LFS pull again from the data checkout. The build reprocesses tracking, the table, audit, models, checks, calls and replays. Checks can run silently for many minutes while refitting shuffled comparisons. Wait for **BUILD FINISHED**. A failed calibration or placebo check stops the build. Investigate before using any pre-existing output files.

Start Streamlit again. The **SAMPLE DATA** label should be gone. **Match plan** should open on the middle third with a **Press** call and a balance line, and **Review** should show players on the pitch. Turnovers are marked discussion only; that is expected. If you still see sample data, check the last successful build and the saved files in `data/aggregates/`.

## 3. Take a private copy to a meeting

```powershell
.\.venv\Scripts\python.exe scripts/export_app.py
```

Open `archive/xpress.html` in a recent Edge, Chrome or Firefox browser. This copy works offline. Regenerate after changes. Keep it private. The second export in `archive/xpress-site/dist/` loads replay files on demand and needs a web server. Preview it locally with

```powershell
.\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1 --directory archive/xpress-site/dist
```

Visit [the static preview](http://127.0.0.1:8000). Do not host the repository root or commit the exports.

## 4. Deploy privately with SSH

Use an access-controlled Linux server you trust and are permitted to use with the data. The static export has the same four views as Streamlit. It requires only SSH and Python 3 on the server.

1. Complete step 3. Replace `analyst@server` below with your SSH destination. From your laptop create a new private directory on the server, then copy only the contents of the static build.

   ```sh
   ssh analyst@server "mkdir -m 700 xpress-review"
   scp -r archive/xpress-site/dist/. analyst@server:xpress-review/
   ```

2. Start the server on its loopback interface and forward it to your laptop in one session.

   ```sh
   ssh -L 127.0.0.1:8765:127.0.0.1:8765 analyst@server "python3 -m http.server 8765 --bind 127.0.0.1 --directory xpress-review"
   ```

3. Open [the forwarded workspace](http://127.0.0.1:8765/). Check a replay and the Evidence page. Ctrl+C ends the session. No public port or inbound firewall rule is needed.

This is a private review setup. Anyone with access to the site can save its files. A public code repository can host the source and still keep the study data separate. For a public demonstration, use the sample-only Streamlit app in a clean checkout without study outputs, secrets or mounted data.
