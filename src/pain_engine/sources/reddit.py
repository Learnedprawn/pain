from __future__ import annotations

from datetime import UTC, datetime

import httpx

from pain_engine.config import Settings
from pain_engine.schemas import SourceItem


class RedditSource:
    def __init__(self, settings: Settings):
        self.settings = settings

    def fetch(self) -> list[SourceItem]:
        items: list[SourceItem] = []
        headers = {"User-Agent": self.settings.reddit_user_agent}
        with httpx.Client(headers=headers, timeout=20.0) as client:
            for subreddit in self.settings.reddit_subreddits:
                listings = [
                    (f"https://www.reddit.com/r/{subreddit}/hot.json", "post"),
                    (f"https://www.reddit.com/r/{subreddit}/comments.json", "comment"),
                ]
                for url, kind in listings:
                    response = client.get(url, params={"limit": self.settings.reddit_limit})
                    response.raise_for_status()
                    payload = response.json()
                    for child in payload.get("data", {}).get("children", []):
                        data = child.get("data", {})
                        body = data.get("selftext") or data.get("body") or data.get("title") or ""
                        items.append(
                            SourceItem(
                                source="reddit",
                                external_id=f"{kind}:{data['id']}",
                                author=data.get("author"),
                                title=data.get("title"),
                                body=body,
                                url=f"https://reddit.com{data.get('permalink', '')}",
                                created_at=datetime.fromtimestamp(data["created_utc"], tz=UTC).replace(tzinfo=None),
                                score=data.get("score"),
                                metadata={"subreddit": subreddit, "kind": kind},
                            )
                        )
        return items
