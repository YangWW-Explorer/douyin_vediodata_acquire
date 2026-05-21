from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query

from src.database.db import SessionLocal, init_db
from src.database.repository import Repository
from src.douyin.oauth import exchange_code_for_token

app = FastAPI(title="Douyin OAuth Callback Server")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/douyin/callback")
def douyin_callback(code: str = Query(...), state: str | None = Query(default=None)) -> dict[str, str]:
    del state
    try:
        token_payload = exchange_code_for_token(code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with SessionLocal() as session:
        repo = Repository(session)
        account = repo.upsert_account(
            platform="douyin",
            open_id=token_payload["open_id"],
            account_name=token_payload.get("open_id"),
        )
        repo.upsert_token(account.id, token_payload)
        session.commit()

    return {"message": "授权成功，token 已保存。"}
