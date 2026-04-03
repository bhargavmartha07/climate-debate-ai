# AI Climate Debate Simulator

A multi-agent AI application that simulates a structured debate on climate policy between the USA, EU, and China. 

## Features
- **Multi-Agent Orchestration**: Sequential turns (USA -> EU -> China).
- **RAG System**: Agents ground their arguments in local policy data stored in JSON files.
- **Local-First AI**: Runs using Ollama and Llama3.
- **Modern UI**: Dark mode, glassmorphism, and responsive design.

## Prerequisites
- Docker and Docker Compose
- Ollama (installed locally if you wish to run without Docker, otherwise managed by Compose)

## Setup & Usage

1. **Clone the repository.**
2. **Setup environment**:
   ```bash
   cp .env.example .env
   ```
3. **Download the model**:
   Before running the full stack, ensure the model is pulled in Ollama.
   ```bash
   docker exec -it climate-debate-ai-ollama-1 ollama pull llama3:8b
   ```
   *(Wait for pulling to complete)*

4. **Launch the stack**:
   ```bash
   docker-compose up -d
   ```
5. **Access the UI**:
   Open [http://localhost:8000](http://localhost:8000) in your browser.

## API Endpoints

- `GET /health`: Basic health check.
- `GET /policies/{country_code}`: Retrieve policy data (usa, eu, china).
- `POST /debate/start`: Initiate a debate session.
  - Body: `{"topic": "text", "rounds": 1-5}`

## Project Structure
- `agents/`: Debater agent logic and prompt engineering.
- `core/`: RAG service and database (ChromaDB) management.
- `data/policies/`: Ground truth policy JSON files.
- `static/`: Frontend HTML and JavaScript.
- `main.py`: FastAPI application entry point.
