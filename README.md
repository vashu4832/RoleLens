# RoleLens

RoleLens helps you tailor a resume to a job opening. Upload your resume, paste the job description, and see which requirements your resume supports. Open any match to read the exact passages behind it.

For example, a job may ask for REST APIs and Docker. If your resume describes an API you built but never mentions containers, RoleLens can show the API project as evidence and flag Docker as **Not Evidenced**. That means the resume didn't show it. You may already have the skill.

## What you can do

- **Analysis Results** shows your alignment score, the evidence behind it, and the most important gaps.
- **Skills Intelligence** lets you filter by skill or match status and plan what to practice over the next week and month.
- **Resume Coach** suggests edits you can change and checks how easily a hiring system might read the file.
- **Interview Studio** creates 12 practice questions and gives feedback on your answers.
- **Ask RoleLens** answers questions about your resume and the job with supporting quotations.

Download the report as a PDF, the skills table as a CSV, or edited suggestions as a Word document.

## Run RoleLens on your computer

You need **Python 3.11** with pip and a web browser. You can try the sample report without an API key. To analyze your own documents, you'll also need internet access and a Gemini API key.

### 1. Open the project folder

If you downloaded `RoleLens.zip`, extract it first. Open a terminal in the folder containing `app.py` and `requirements.txt`. On Windows, open that folder in File Explorer, type `powershell` in the address bar, and press Enter.

### 2. Install the app

Run the commands for your system once. They create a folder called `.venv` and install the packages RoleLens needs. If you already ran RoleLens from this folder, keep your existing `.venv` and skip to step 4.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `py` cannot find Python 3.11, run `python --version`. If it shows 3.11, use `python -m venv .venv` for the first command. Otherwise install Python 3.11 and reopen PowerShell.

**macOS or Linux**

```bash
python3.11 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

### 3. Add a Gemini key, or skip this step for the demo

Get a key from [Google AI Studio](https://aistudio.google.com/api-keys). In the folder with `app.py`, copy `.env.example` and name the copy `.env`. **If you already have a .env file, keep it.**

Open `.env` in a text editor. Paste your key after the equals sign on the first line and save the file. Leave the other settings as they are.

```dotenv
GEMINI_API_KEY=replace_this_with_your_key
```

Keep this file private. Make sure the filename is `.env`, without a `.txt` ending.

### 4. Start RoleLens

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS or Linux**

```bash
./.venv/bin/python -m streamlit run app.py
```

Open the **Local URL** printed in your terminal, usually [http://localhost:8501](http://localhost:8501). Keep the terminal open while you use the app. Press **Ctrl+C** to stop it. Next time, you only need step 4.

### 5. Try your first analysis

For a local preview, click **View sample report**. The demo always uses the same fictional example. It works offline after installation.

For a real report, open **New Analysis** and follow these steps.

1. Upload a text-readable PDF, DOCX, or UTF-8 TXT resume.
2. Paste the posting into **Job description** or select **Upload PDF** to use a file. Choose **Paste text** to return to your draft.
3. Click **Analyze my fit** to send the selected document text to Gemini. While the app works, a single animated status replaces the button. Typing and uploading alone do not start analysis.
4. Open **Skills Intelligence** and expand a requirement to check its source. Review any suggested edits before using them.

**Privacy** — The app runs on your computer. Live analysis sends extracted text, including any contact details, to Google. Chat and practice also send your input and relevant context. Remove sensitive information first and review [Google's terms](https://aistudio.google.com/docs/terms). Use **Privacy & Settings → Clear Session** to remove your local session data. This cannot recall data already sent or remove downloaded files.

## Common problems

| What you see | What to try |
| --- | --- |
| Python command missing | Install Python 3.11 and reopen your terminal. On Windows, check that the Python launcher is installed. |
| Gemini key missing | Check the file name and location, then stop and restart the app. **Privacy & Settings** shows whether a key was found. |
| PDF has no readable text | Try selecting a sentence in the PDF. If you can't, use text recognition (OCR) or upload a DOCX or TXT copy. |
| Analysis is rechecking a requirement | Let it finish. RoleLens keeps verified results and asks Gemini to redo incomplete ones. |
| Report interrupted | Keep the tab open and click **Analyze my fit** again with the same files to reuse completed steps. For a quota error, check [AI Studio usage](https://aistudio.google.com/usage). |
| A suggested edit is missing | RoleLens hides edits that add numbers it can't verify in the cited passage. Check your original wording before adding a metric. |

Files can be up to 10 MiB each, with up to 30 PDF pages, 60,000 extracted characters, and 100 text chunks per document. Only PDF files have page references. Check tables and multi-column layouts for reading-order problems.

## How to read the score

A required skill has a weight of 5, a preferred skill 3, a responsibility 2, and a nice-to-have 1. A match earns the full weight, a partial match earns half, and a requirement without evidence earns zero. RoleLens divides the points earned by the total possible points and multiplies by 100.

For example, a matched required skill and a partially matched preferred skill earn 6.5 of 8 points, or **81.25%**. The score measures evidence in this resume for this job. It cannot predict a hiring decision. Check the quotations and use your judgment.

<details>
<summary>Optional model settings and troubleshooting</summary>

The defaults are in `.env.example`. The app reads environment variables first, then Streamlit secrets, then `.env`. Restart after changes.

- `GEMINI_MODEL=gemini-3.1-flash-lite` starts immediately.
- `GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite` takes over if a generation request times out after eight seconds or returns HTTP 408 or 504. A successful switch lasts for this session. The backup timeout is 75 seconds per request. Retries can add time and use quota. Set this value to `off` to use only the primary with the longer timeout.
- `GEMINI_EMBEDDING_MODEL=gemini-embedding-2` helps find relevant passages. If this fails, the app labels the switch to keyword matching.
- `APP_ACCESS_PASSWORD` optionally adds a simple password for private use.

**Privacy & Settings** shows the active model. A configured key still needs access to those models and enough quota. Switching models does not resolve authentication or quota errors.

For a quick check, upload a TXT resume describing a Python API project and paste a job requiring Python and preferring Docker. Verify that the project is quoted for Python and that Docker has no evidence if absent. Try chat, a practice question and a download, then clear the session.

</details>

<details>
<summary>Developer notes, tests and packaging</summary>

- `core/document_parser.py` extracts PDF blocks with PyMuPDF, Word headings/paragraphs/tables with python-docx and text with strict UTF-8 decoding. `core/chunker.py` groups text by page and section, aiming for around 1,500 characters with bounded paragraph overlap.
- `core/extraction.py` independently extracts a cited resume profile and job requirements. `core/gemini_client.py` uses the [official SDK](https://aistudio.google.com/docs/get-started), [Gemini 3.1 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite) and [Pydantic structured output](https://aistudio.google.com/docs/structured-output). API failures use bounded retries with exponential backoff and jitter.
- `core/embeddings.py` batches individual Content objects with [Embedding 2 task prefixes](https://aistudio.google.com/docs/embeddings). It validates cardinality, 768 dimensions, finite values and nonzero norms, then caches vectors by model, dimension and input digest within a session.
- `core/retrieval.py` ranks unit vectors by dot product (cosine similarity). For each requirement, up to four resume chunks go to the classifier. Chat also retrieves up to three JD chunks. Word-overlap retrieval is the explicit fallback. Similarity never contributes directly to the score.
- `core/analyzer.py` checks for exactly one judgment per requirement, verifies that each quote belongs to that requirement’s retrieved evidence and computes guidance. `core/scoring.py` applies the formula below. Coaching and practice requests use the resulting grounded context. The Streamlit pages are in `ui/pages`.
- `core/report_generator.py` creates a ReportLab PDF, a Pandas CSV and editable Word suggestions in memory. Edits are reflected in subsequent PDF and DOCX downloads. No automatic resume submission or claim verification is performed.

## Verification and packaging

Run the following commands inside the virtual environment. If you followed the setup above, replace `python` with `.\.venv\Scripts\python.exe` on Windows or `./.venv/bin/python` on macOS and Linux.

```bash
python -m pytest -q
python -m pip check
python -m pip install ruff==0.17.7
python -m ruff check .
python -m ruff format --check .
python -m compileall -q app.py core ui tests
python package_app.py
```

The tests use synthetic data and mocked Gemini responses. The packaging command creates `RoleLens.zip` from an explicit set of project files. Extract it into a **new directory outside any other Git repository** for a standalone deployment. The included [Manrope font](https://fonts.google.com/specimen/Manrope) is distributed under the SIL Open Font License in `static/Manrope-OFL.txt`.

</details>

<details>
<summary>Optional deployment with GitHub and Streamlit Community Cloud</summary>

1. Create an empty private GitHub repository under an account you control. In the clean, extracted project directory run the following with Git installed. These commands work in PowerShell and POSIX shells.

```bash
git init -b main
git add .gitignore .env.example .streamlit/config.toml app.py core ui tests static requirements.txt pyproject.toml README.md AGENTS.md package_app.py
git status --short
git diff --cached --stat
```

2. Verify that no secrets, documents, generated reports or environment directories are staged. Replace YOUR_ACCOUNT and YOUR_REPO with the intended destination, then verify the remote before pushing.

```bash
git commit -m "Build RoleLens career intelligence workspace"
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPO.git
git remote -v
git push -u origin main
```

3. Sign into [Streamlit Community Cloud](https://share.streamlit.io/), connect GitHub and choose **Create app**. Select your repository, branch `main` and entry point `app.py`. Open **Advanced settings**, select **Python 3.11** and add secrets in TOML. Replace the placeholder privately, or omit the key for demo-only access. Set a private password if needed.

```toml
GEMINI_API_KEY = "replace-in-the-secrets-panel"
GEMINI_MODEL = "gemini-3.1-flash-lite"
GEMINI_FALLBACK_MODEL = "gemini-3.5-flash-lite"
GEMINI_EMBEDDING_MODEL = "gemini-embedding-2"
APP_ACCESS_PASSWORD = ""
```

4. Deploy, verify access settings and run the quick check in the model settings section. Update secrets through the Cloud app settings when rotating keys. See the [official deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). No separate backend or Docker service is required.

</details>
