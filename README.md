# Personal AI Finance Analyzer

Full-stack web app for uploading bank transaction CSV files, cleaning messy data, categorizing spending, detecting anomalies, generating Plotly charts, and asking natural-language finance questions with the Groq API free tier.

## Features

- CSV upload with flexible Indonesian and English column detection.
- Data cleaning for dates, Rupiah amounts, debit/credit columns, duplicates, and derived time fields.
- Rule-based transaction categories with optional Groq recategorization for `Others`.
- Dashboard with monthly spending, category donut, daily trend, and category heatmap charts.
- Statistical and IsolationForest anomaly detection.
- Budget recommendation card using a Groq prompt, with a local fallback when `GROQ_API_KEY` is not set.
- Chat assistant using summarized transaction data only, not the full CSV.

## Project Structure

```text
finance-analyzer/
├── backend/
│   ├── main.py
│   ├── cleaner.py
│   ├── classifier.py
│   ├── analyzer.py
│   ├── charts.py
│   ├── llm.py
│   ├── requirements.txt
│   └── sample_transactions.csv
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── components/
│   ├── package.json
│   └── vite.config.js
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── README.md
```

## Groq API Key

1. Open `https://console.groq.com`.
2. Sign up or log in.
3. Create an API key from the API keys page.
4. Copy `.env.example` to `.env`.
5. Set `GROQ_API_KEY=your_key_here`.

The app still runs without a key. Budget and chat endpoints return deterministic local fallback responses until the key is configured.

## Run Locally

### Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Open:

- Frontend: `http://localhost:3000`
- Backend API docs: `http://localhost:8000/docs`

### Manual Development

Backend:

```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

## CSV Format

The upload accepts CSV files up to 10MB. Column names are flexible:

- Date: `date`, `tanggal`, `transaction_date`, `Date`
- Amount: `amount`, `jumlah`, `nominal`, `debit`, `credit`, `Amount`
- Description: `description`, `keterangan`, `narasi`, `merchant`, `Description`

Amounts should be signed when using a single amount column: negative for expenses, positive for income. If `debit` and `credit` columns exist, the backend converts debit to expenses and credit to income.

Sample file:

- [backend/sample_transactions.csv](backend/sample_transactions.csv)
- API download: `http://localhost:8000/api/sample`

## API Endpoints

- `POST /api/upload`
- `POST /api/categorize`
- `GET /api/charts/monthly?month=all`
- `GET /api/anomalies`
- `POST /api/budget-recommend`
- `POST /api/chat`
- `GET /api/sample`
- `GET /api/health`

## Deploy to Hugging Face Spaces

Use the included root `Dockerfile` with a Hugging Face Docker Space.

1. Create a new Space at `https://huggingface.co/spaces`.
2. Choose `Docker` as the Space SDK.
3. Push this repository to the Space.
4. In Space settings, add secrets:
   - `GROQ_API_KEY`
   - `GROQ_MODEL=llama-3.1-8b-instant`
   - `MAX_TOKENS=1024`
5. The container exposes the app on Hugging Face's provided `PORT` using FastAPI and serves the built React UI from `backend/static`.

## Screenshots

Screenshots below were captured from the running app with `backend/sample_transactions.csv`:

![Upload and cleaning](docs/screenshots/upload.png)
![Dashboard charts](docs/screenshots/dashboard.png)
![Anomaly cards](docs/screenshots/anomalies.png)
![Budget plan](docs/screenshots/budget.png)
![Chat assistant](docs/screenshots/chat.png)

To refresh them after UI changes, run the backend and frontend, then:

```bash
cd frontend
npm run screenshots
```

## Notes

- No database is used. Uploaded data is stored in backend memory for the current server process.
- No paid APIs are required. Groq is the only external LLM integration.
- Groq calls retry with exponential backoff on `429` and transient server errors.
- The UI includes the privacy note: `Data diproses di browser/server lokal, tidak disimpan permanen`.
