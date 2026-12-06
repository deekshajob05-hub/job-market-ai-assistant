# Job Market AI Assistant

An AI assistant for exploring the Indian tech job market. Ask a question in plain English and get an answer backed by real job data: either a live SQL query over a MySQL database, or a retrieval-augmented (RAG) answer for career-advice questions.

Live demo: TODO add link after deployment

## What it does

- Answers data questions such as "Which cities have the most jobs?" by generating a safe, read-only SQL query and showing the result as a summary, a chart and a table.
- Answers career questions such as "How do I become a Data Analyst?" using retrieval over a knowledge base built from the job data, and shows the sources it used.
- Shows the SQL query behind every data answer.
- Refuses unsafe or out-of-scope requests.

## Features

- Text-to-SQL with Gemini, executed through a read-only database user
- SQL safety validation that blocks destructive or unsafe statements
- RAG pipeline with embeddings and similarity search over the job knowledge base
- Intent routing that sends each question to SQL, RAG, or a refusal
- Per-client rate limiting
- FastAPI REST API and a plain HTML, CSS and JavaScript frontend
- Installable web app (manifest and service worker)
- Automated tests for the router, SQL guard, rate limiter and RAG engine
- Dataset of 23,201 Indian tech job listings

## How it works

```
Question
   |
   v
Rate limiter --> Intent router
                     |
        +------------+-------------+
        |            |             |
     SQL path     RAG path      Refusal
        |            |        (blocked or
  Gemini writes   Embed the    out of scope)
  the SQL query   question
        |            |
  SQL guard checks   Retrieve the closest
  the query          knowledge cards
        |            |
  MySQL (read-only)  Gemini writes the answer
        |            from the retrieved cards
        +-----+------+
              |
              v
   JSON response --> Frontend (summary, chart, table, sources, SQL)
```

If the SQL path fails, the request falls back to the RAG path.

## Tech stack

Python, FastAPI, MySQL, Google Gemini API, NumPy (vector search), HTML, CSS, JavaScript

## Project structure

```
backend/
  main.py            API routes (/api/chat, /api/ask, /api/stats, /api/health)
  router.py          intent classification and routing
  sql_engine.py      text-to-SQL generation and execution
  sql_guard.py       SQL safety validation
  rag_engine.py      retrieval and answer generation
  embeddings.py      embedding helpers
  limiter.py         rate limiting
  db.py              database connection
  load_data.py       loads the job dataset into MySQL
  knowledge/         knowledge cards and vectors for RAG
  test_*.py          automated tests
frontend/
  index.html, app.js, style.css, sw.js, manifest.json
```

## Run it locally

1. Clone the repository and create a virtual environment.

```
git clone https://github.com/deekshajob05-hub/job-market-ai-assistant.git
cd job-market-ai-assistant/backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

2. Create a MySQL database and load the job data with `load_data.py`.

3. Create a file named `.env` in the backend folder. Never commit this file.

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=your_model_name
TODO add your database variables here, for example host, user, password, database name
```

4. Start the server from the backend folder.

```
uvicorn main:app --reload
```

5. Open http://127.0.0.1:8000 in your browser.

## Run the tests

```
cd backend
python -m pytest
```

## Example questions

- How many jobs are in the dataset?
- Which cities have the most jobs?
- What are the best job roles?
- What skills should I learn for Data Scientist?
- How do I become a Data Analyst?
- Which jobs are fresher friendly?

## Security notes

- The API key is read from environment variables and is never stored in the repository.
- Generated SQL runs through a guard that only allows read-only queries, and the database user has read-only permissions.
- Requests are rate limited.

## Dataset

TODO add the dataset source and the date it was collected.

## Author

Diksha - [GitHub](https://github.com/deekshajob05-hub) - [LinkedIn](https://linkedin.com/in/diksha-pujari-819b75366)
