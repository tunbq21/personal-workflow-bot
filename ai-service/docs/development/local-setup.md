# Local Setup

This document describes how to set up the development environment and run `ai-service` locally.

## Prerequisites

- Python 3.13 or newer.
- Git.
- MongoDB Atlas account (or a local running MongoDB instance).

## Setup Steps

1. **Install `uv`** (if not already installed):
   ```powershell
   pip install uv
   ```

2. **Clone the Repository** and navigate to `ai-service`:
   ```powershell
   cd personal-workflow-bot/ai-service
   ```

3. **Restore Environment**:
   Initialize and sync all dependencies from `pyproject.toml` into a virtual environment `.venv`:
   ```powershell
   python -m uv sync
   ```

4. **Configure Environment Variables**:
   Copy `.env.example` to `.env` and fill in the required keys:
   ```powershell
   cp .env.example .env
   ```

   Required fields:
   - `LLM_PROVIDER`: Either `gemini` or `openai` or `anthropic`.
   - `LLM_MODEL`: e.g. `gemini-2.5-flash` or `gpt-4o-mini`.
   - `GEMINI_API_KEY` (if using Gemini)
   - `OPENAI_API_KEY` (if using OpenAI)
   - `MONGODB_URI`: MongoDB connection URI (e.g. `mongodb+srv://...` or `mongodb://localhost:27017`)
   - `MONGODB_DB_NAME`: Tên database lưu trữ checkpoint.

5. **Initialize pre-commit hooks**:
   ```powershell
   .venv/Scripts/pre-commit install
   ```

6. **Run the Agent CLI**:
   Run the interactive CLI to chat with the agent and verify checkpointing:
   ```powershell
   .venv/Scripts/python src/main.py
   ```
