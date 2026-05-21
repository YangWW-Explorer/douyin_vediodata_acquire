from __future__ import annotations

import argparse
import sys
from datetime import date

from src.database.db import SessionLocal, init_db
from src.database.repository import Repository
from src.douyin.oauth import build_auth_url
from src.douyin.token_manager import ensure_valid_access_token
from src.douyin.video_metrics import fetch_user_videos, fetch_video_metrics
from src.normalizer.metrics import normalize_metrics, normalize_post
from src.utils.logger import get_logger
from src.utils.time_utils import parse_date

logger = get_logger(__name__)


def sync_douyin(target_date: date) -> int:
    synced_rows = 0
    with SessionLocal() as session:
        repo = Repository(session)
        accounts = repo.list_accounts("douyin")
        if not accounts:
            raise RuntimeError("还没有授权账号，请先执行 auth-url 并完成回调授权。")

        for account in accounts:
            access_token = ensure_valid_access_token(repo, account.id)
            videos = fetch_user_videos(access_token, account.open_id or "")
            for video in videos:
                normalized_post = normalize_post({**video, "account_id": account.id})
                if not normalized_post["post_id"]:
                    continue
                repo.upsert_post(normalized_post)

            item_ids = [str(video.get("item_id") or video.get("post_id")) for video in videos if video.get("item_id") or video.get("post_id")]
            metrics_rows = fetch_video_metrics(access_token, account.open_id or "", item_ids, target_date)
            metrics_map = {str(row.get("item_id") or row.get("post_id")): row for row in metrics_rows}

            for video in videos:
                post_id = str(video.get("item_id") or video.get("post_id") or "")
                if not post_id:
                    continue
                raw_metrics = {**video, **metrics_map.get(post_id, {}), "account_id": account.id, "data_date": target_date}
                normalized_metrics = normalize_metrics(raw_metrics)
                if not normalized_metrics["post_id"]:
                    continue
                repo.upsert_post_metrics(normalized_metrics)
                synced_rows += 1

        session.commit()
    logger.info("Fetched %s douyin metric snapshots", synced_rows)
    return synced_rows


def run_ai_review(target_date: date) -> dict:
    from src.ai.review_agent import generate_daily_review

    result = generate_daily_review(target_date)
    logger.info("Generated AI review for %s", target_date.isoformat())
    return result


def run_export_obsidian(target_date: date) -> str:
    from src.sync.obsidian_exporter import export_daily_review

    path = export_daily_review(target_date)
    logger.info("Generated Obsidian review: %s", path)
    return path


def run_daily(date_str: str | None) -> None:
    from src.sync.feishu_manual_fields import sync_manual_fields_from_feishu
    from src.sync.feishu_sync import sync_to_feishu

    target_date = parse_date(date_str)
    logger.info("Start daily sync")
    sync_douyin(target_date)
    feishu_result = sync_to_feishu(target_date)
    logger.info("Synced records to Feishu: %s", feishu_result)
    manual_count = sync_manual_fields_from_feishu()
    logger.info("Synced %s manual fields from Feishu", manual_count)
    run_ai_review(target_date)
    run_export_obsidian(target_date)
    logger.info("Finished daily sync")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Douyin Content Review Assistant CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("auth-url")
    subparsers.add_parser("run-scheduler")

    for name in ["sync-douyin", "sync-feishu", "export-obsidian", "ai-review", "run-daily"]:
        command = subparsers.add_parser(name)
        command.add_argument("--date", dest="date_str", default=None)

    subparsers.add_parser("sync-feishu-manual-fields")
    return parser


def main(argv: list[str] | None = None) -> int:
    init_db()
    args = build_parser().parse_args(argv)

    if args.command == "auth-url":
        print(build_auth_url())
        return 0
    if args.command == "sync-douyin":
        sync_douyin(parse_date(args.date_str))
        return 0
    if args.command == "sync-feishu":
        from src.sync.feishu_sync import sync_to_feishu

        result = sync_to_feishu(parse_date(args.date_str))
        print(result)
        return 0
    if args.command == "sync-feishu-manual-fields":
        from src.sync.feishu_manual_fields import sync_manual_fields_from_feishu

        print(sync_manual_fields_from_feishu())
        return 0
    if args.command == "export-obsidian":
        print(run_export_obsidian(parse_date(args.date_str)))
        return 0
    if args.command == "ai-review":
        print(run_ai_review(parse_date(args.date_str)))
        return 0
    if args.command == "run-daily":
        run_daily(args.date_str)
        return 0
    if args.command == "run-scheduler":
        from src.scheduler.jobs import start_scheduler

        start_scheduler()
        return 0
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except Exception as exc:
        logger.error("%s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
