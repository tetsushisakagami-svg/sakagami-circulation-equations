#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阪上循環方程式群 (sakagami-circulation-equations) 検索ヒット率改善ガイド
Search Indexing & Discoverability Playbook (Standard Library Only)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any


@dataclass(frozen=True)
class GuideItem:
    item_id: str
    category: str
    priority: str  # HIGH / MEDIUM / LOW
    title: str
    action: str
    why: str


PLAYBOOK: tuple[GuideItem, ...] = (
    GuideItem(
        item_id="SEO-01",
        category="公開・アクセス",
        priority="HIGH",
        title="公開状態とログイン不要アクセスの確認",
        action="GitHubリポジトリや公開ページをPublicにし、認証なしでHTML/Markdownが読めるか確認する。",
        why="クローラーは認証やアプリ内制限を越えられないため、未公開・限定公開だと検索に出にくい。",
    ),
    GuideItem(
        item_id="SEO-02",
        category="クローラ導線",
        priority="HIGH",
        title="Google Search Console / サイトマップ登録",
        action="GitHub Pagesや独自ドメインがある場合はSearch Consoleでプロパティ所有確認とURL検査・インデックス登録を行う。",
        why="新着ページや更新直後のURLは、手動リクエストがあると巡回されやすくなる。",
    ),
    GuideItem(
        item_id="SEO-03",
        category="コンテンツ設計",
        priority="HIGH",
        title="README.md と About欄のキーワード一致",
        action="About欄・h1見出し・冒頭段落に『阪上循環方程式群』『Sakagami Circulation Equations』『tetsushisakagami-svg』を自然に含める。",
        why="検索エンジンはタイトル・見出し・説明文の一致度からページの主題を推定する。",
    ),
    GuideItem(
        item_id="SEO-04",
        category="HTMLメタ情報",
        priority="MEDIUM",
        title="Webページ側の title / description / canonical 整備",
        action="HTMLを作る場合は <title>、<meta name=\"description\">、正規URLの <link rel=\"canonical\"> を設定する。",
        why="重複URLの分散を防ぎ、検索結果スニペットの文言をコントロールしやすくなる。",
    ),
    GuideItem(
        item_id="SEO-05",
        category="外部リンク・共有",
        priority="MEDIUM",
        title="Instagram・プロフィール・解説記事からの一本化リンク",
        action="SNSやノートの導線は分散させず、一次ソースとなるGitHub URLまたは公式ページへ集約して共有する。",
        why="外部からの参照が増えるとクローラーがURLを発見しやすくなる。",
    ),
    GuideItem(
        item_id="SEO-06",
        category="機械可読性",
        priority="MEDIUM",
        title="llms.txt / machine_readable.json / VERSIONS.md の整合",
        action="バージョン表記や主要ファイル名をREADMEと一致させ、更新履歴をわかりやすく残す。",
        why="人間だけでなく検索・要約系のツールにも一次情報として引用されやすくなる。",
    ),
    GuideItem(
        item_id="SEO-07",
        category="継続運用",
        priority="LOW",
        title="用語解説・再現手順・限界注記の充実",
        action="数式名だけでなく『何を確認できるか』『前提・未検証の境界』を具体的に書いて滞在・再訪価値を高める。",
        why="単なる告知ページより、質問意図に合う技術解説のほうがクエリに一致しやすい。",
    ),
)


def inspect_local_repo(repo_dir: Path) -> dict[str, Any]:
    """手元リポジトリの最低限の検索親和要素を点検する（存在しなくても安全に返す）。"""
    if not repo_dir.exists():
        return {"exists": False, "path": str(repo_dir), "checks": {}}

    readme_path = repo_dir / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8", errors="ignore") if readme_path.exists() else ""

    html_files = list(repo_dir.rglob("*.html"))
    has_title = False
    has_meta_desc = False
    has_canonical = False
    for hp in html_files[:20]:
        content = hp.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"<title>.*?</title>", content, re.I | re.S):
            has_title = True
        if re.search(r'<meta\s+name=["\']description["\']', content, re.I):
            has_meta_desc = True
        if re.search(r'<link\s+rel=["\']canonical["\']', content, re.I):
            has_canonical = True

    checks = {
        "readme_md": readme_path.exists(),
        "mentions_japanese_name": "阪上循環方程式群" in readme_text,
        "mentions_english_name": "Sakagami Circulation Equations" in readme_text,
        "llms_txt": (repo_dir / "llms.txt").exists(),
        "machine_readable_json": (repo_dir / "machine_readable.json").exists(),
        "versions_md": (repo_dir / "VERSIONS.md").exists(),
        "html_pages_found": len(html_files),
        "html_has_title": has_title,
        "html_has_meta_description": has_meta_desc,
        "html_has_canonical": has_canonical,
    }
    score = sum(
        1
        for k, v in checks.items()
        if k != "html_pages_found" and bool(v)
    )
    max_score = len(checks) - 1
    return {
        "exists": True,
        "path": str(repo_dir.resolve()),
        "score": f"{score}/{max_score}",
        "checks": checks,
    }


def print_playbook(audit: dict[str, Any] | None = None) -> None:
    print("=" * 76)
    print("阪上循環方程式群 検索ヒット率改善ガイド")
    print("=" * 76)
    for item in PLAYBOOK:
        print(f"[{item.priority:6s}] {item.item_id} ({item.category}) - {item.title}")
        print(f"  実施: {item.action}")
        print(f"  理由: {item.why}")
    if audit is not None:
        print("-" * 76)
        print("ローカル点検結果:")
        print(json.dumps(audit, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="検索ヒット率改善の手引きを表示・点検します。")
    parser.add_argument("--repo-dir", type=Path, help="点検したいローカルリポジトリのパス")
    parser.add_argument("--json", action="store_true", help="JSON形式で出力する")
    args = parser.parse_args()

    audit = inspect_local_repo(args.repo_dir) if args.repo_dir else None
    if args.json:
        payload = {
            "playbook": [item.__dict__ for item in PLAYBOOK],
            "local_audit": audit,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_playbook(audit=audit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
