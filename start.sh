#!/usr/bin/env bash

# Colors
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${CYAN}======================================================${NC}"
echo -e "${CYAN}   Acme Enterprise Solutions — 3D Website & AI API   ${NC}"
echo -e "${CYAN}======================================================${NC}"

# Check .env
if [ ! -f .env ]; then
  echo -e "${RED}[ERROR] .env file not found!${NC}"
  exit 1
fi

# Trap to kill both processes on Ctrl+C
trap "kill 0" EXIT

echo -e "${GREEN}Starting FastAPI Backend on http://localhost:8000 ...${NC}"
.venv/bin/python -m uvicorn backend.server:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

sleep 2

echo -e "${GREEN}Starting Vite Frontend on http://localhost:5173 ...${NC}"
cd frontend && npm run dev &
FRONTEND_PID=$!

echo -e "${CYAN}------------------------------------------------------${NC}"
echo -e "${GREEN}✨ Application is running!${NC}"
echo -e "   - Frontend: ${CYAN}http://localhost:5173${NC}"
echo -e "   - Backend:  ${CYAN}http://localhost:8000${NC}"
echo -e "   - API Docs: ${CYAN}http://localhost:8000/docs${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop both servers.${NC}"
echo -e "${CYAN}------------------------------------------------------${NC}"

wait
