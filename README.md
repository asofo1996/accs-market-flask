# ACC's Market YouTube Watcher (Flask)

- 조건(Topic, Subscribers, Price, Income, Monetization)을 워치(Watch)로 저장
- APScheduler가 주기(기본 30분, 1분도 가능)마다 사이트를 크롤링 → 결과를 SQLite에 저장
- UI에서 필터 링크와 최신 결과를 즉시 확인
- 각 워치에는 직전 실행 메타데이터가 기록됩니다:
  - `last_parsed`(파싱), `last_saved`(저장 시도 unique), `last_skipped`(스킵), `last_error`, `last_run_at`

## Run
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python -c "from app import init_db; init_db()"
flask --app app run --reload
http://localhost:5000
