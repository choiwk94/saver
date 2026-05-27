#!/usr/bin/env bash
# KBL Manager 실행 스크립트
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "🏀 KBL 농구 감독 게임 시작..."

# Backend
echo "→ 백엔드 패키지 설치 중..."
pip install -r "$ROOT/backend/requirements.txt" -q

echo "→ 백엔드 서버 실행 (포트 8000)..."
cd "$ROOT/backend"
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "  Backend PID: $BACKEND_PID"

# Frontend
echo "→ 프론트엔드 패키지 설치 중..."
cd "$ROOT/frontend"
npm install -q

echo "→ 프론트엔드 개발 서버 실행 (포트 5173)..."
npm run dev &
FRONTEND_PID=$!
echo "  Frontend PID: $FRONTEND_PID"

echo ""
echo "✅ 게임 실행 완료!"
echo "   브라우저에서 http://localhost:5173 접속하세요"
echo ""
echo "종료: Ctrl+C"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
