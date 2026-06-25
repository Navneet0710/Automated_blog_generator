# BlogBoard ⚡

BlogBoard is a production-grade, end-to-end, fully automated AI blogging platform. It autonomously schedules, researches, writes, formats, and publishes deep-dive technical articles on Machine Learning and Artificial Intelligence directly to a fast, static-ready React website.

Powered by **LangGraph** for stateful multi-agent workflow execution, **Groq** for blazing-fast LLM inference, and **FastAPI**, it ensures that high-quality, zero-fluff, production-grade articles are generated and deployed automatically.

---

## 🚀 Key Features

*   **Stateful Agent Workflow (LangGraph)**: Uses state-machine design to transition through article research, planning, writing loops, reviewing, formatting, and publication.
*   **Blazing-Fast Inference (Groq)**: Connects to Llama 3 70B via Groq for high-quality, low-latency text generation.
*   **Interactive Web Dashboard**:
    *   **Workflow Graph Visualizer**: A custom, CSS-animated node chart showing the state of the active LangGraph execution in real-time.
    *   **Live Telemetry stream**: Emulator-like CLI window outputting execution trace logs and agent reasoning steps.
    *   **Settings Editor**: Dynamically modify your Groq API keys, local scheduler intervals, and target keywords.
*   **Stunning Tech Aesthetic**: Built with Vanilla CSS, dark glassmorphic panels, glowing neons, and custom loaders.
*   **Auto-Deployment (GitHub Actions)**: Native workflow that executes the writer autonomously on a cron schedule, commits the posts, and pushes back to GitHub, triggering static site deployment.

---

## 🛠️ Technology Stack

*   **Agent Logic**: Python, LangGraph, Groq SDK
*   **Backend Server**: FastAPI, Uvicorn, APScheduler (Background Job Scheduling)
*   **Frontend Dashboard**: React, Vite, Lucide Icons, Vanilla CSS (Standard variables system)

---

## 📦 Project Structure

```text
blogger/
├── backend/
│   ├── app/
│   │   ├── agent.py         # LangGraph workflow, nodes, and state
│   │   ├── main.py          # FastAPI application server & local scheduler
│   │   ├── config.py        # Settings management & API keys
│   │   └── database.py      # Local file-based storage for posts/logs
│   └── requirements.txt     # Python backend dependencies
├── frontend/
│   ├── public/
│   │   └── posts/           # Target folder for generated markdown & index JSON
│   ├── src/
│   │   ├── components/      # React components (Dashboard, MarkdownRenderer)
│   │   ├── styles/          # Modular CSS files (variables, blog, dashboard, main)
│   │   ├── App.jsx          # Main client interface
│   │   └── main.jsx
│   ├── index.html
│   └── package.json
└── .github/
    └── workflows/
        └── generate_articles.yml # GitHub Actions auto-writer Cron
```

---

## ⚙️ Local Setup and Installation

### 1. Prerequisite Environments
Make sure you have **Python 3.10+** and **Node.js v18+** installed.

### 2. Configure Backend
1.  Navigate to the `backend` folder:
    ```bash
    cd backend
    ```
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Create a `.env` file (copied from `.env.example`):
    ```env
    GROQ_API_KEY=your_groq_api_key
    SCHEDULER_INTERVAL_HOURS=24
    FRONTEND_POSTS_DIR=../frontend/public/posts
    ```
4.  Launch the server:
    ```bash
    uvicorn app.main:app --reload
    ```
    *The API will start listening on `http://127.0.0.1:8000`.*

### 3. Configure Frontend
1.  Open a new terminal and navigate to the `frontend` folder:
    ```bash
    cd frontend
    ```
2.  Install packages:
    ```bash
    npm install
    ```
3.  Launch the development server:
    ```bash
    npm run dev
    ```
    *Open `http://localhost:5173` in your browser.*

---

## 🤖 GitHub Actions Setup (Autonomous Publishing)

To enable BlogBoard to write and publish articles to your repository automatically:
1.  Create a new repository on your **GitHub Profile**.
2.  Navigate to your repository **Settings** $\rightarrow$ **Secrets and variables** $\rightarrow$ **Actions**.
3.  Create a **New repository secret**:
    *   **Name**: `GROQ_API_KEY`
    *   **Value**: Paste your Groq API Key (`gsk_...`).
4.  Navigate to **Settings** $\rightarrow$ **Actions** $\rightarrow$ **General** $\rightarrow$ **Workflow permissions**, and check **Read and write permissions** (this allows the bot to commit new articles back to your branch).
5.  Your repository is now configured! The workflow will run automatically at midnight UTC or on-demand via the Actions tab.
