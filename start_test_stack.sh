CACHE_BACKEND=firestore uv run uvicorn api:app --reload --host 0.0.0.0 --port 8000 &
API_PID=$!

# automatically close the fastapi when exiting the script
trap "kill $API_PID 2>/dev/null" EXIT

sleep 2

cd mobile
npx expo start -c