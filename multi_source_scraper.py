from datetime import datetime
from typing import Dict, List
import requests
from memory_layer import memory


class MultiSourceScraper:

    def scrape_google_play(self, app_id: str, limit: int = 30):

        feedback = []

        try:
            from google_play_scraper import reviews
            result, _ = reviews(app_id, lang="en", country="us", count=limit)

            for r in result:
                feedback.append({
                    "source": "google_play",
                    "text": r["content"],
                    "timestamp": r["at"].isoformat() if hasattr(r["at"], "isoformat") else str(r["at"]),
                    "product": app_id
                })

        except Exception as e:
            print("Google Play error:", e)

        return feedback

    # ------------------------------------------------

    def scrape_twitter(self, query: str, limit: int = 30):

        feedback = []

        try:
            import snscrape.modules.twitter as sntwitter
            for i, tweet in enumerate(
                sntwitter.TwitterSearchScraper(query).get_items()
            ):
                if i >= limit:
                    break

                feedback.append({
                    "source": "twitter",
                    "text": tweet.rawContent,
                    "timestamp": tweet.date.isoformat() if hasattr(tweet.date, "isoformat") else str(tweet.date),
                    "product": query
                })

        except Exception as e:
            print("Twitter error:", e)

        return feedback

    # ------------------------------------------------

    def simulate_support_tickets(self):
        now = datetime.utcnow().isoformat()

        tickets = [
            {
                "source": "support_ticket",
                "text": "Login keeps failing after password reset",
                "timestamp": now,
                "product": "internal_support"
            },
            {
                "source": "support_ticket",
                "text": "Payment failed during checkout",
                "timestamp": now,
                "product": "internal_support"
            },
            {
                "source": "support_ticket",
                "text": "App crashes when opening profile page",
                "timestamp": now,
                "product": "internal_support"
            }
        ]

        return tickets

    # ------------------------------------------------

    def scrape_reddit(self, query: str, limit: int = 30):

        feedback = []

        try:
            headers = {"User-Agent": "ai-feedback-intelligence/1.0"}
            response = requests.get(
                "https://www.reddit.com/search.json",
                params={"q": query, "limit": limit, "sort": "new", "t": "month"},
                headers=headers,
                timeout=20
            )
            response.raise_for_status()
            data = response.json()

            posts = data.get("data", {}).get("children", [])
            for post in posts:
                post_data = post.get("data", {})
                text_parts = [post_data.get("title", ""), post_data.get("selftext", "")]
                text = " ".join([p for p in text_parts if p]).strip()
                if not text:
                    continue

                feedback.append({
                    "source": "reddit",
                    "text": text,
                    "timestamp": str(post_data.get("created_utc", "")),
                    "product": post_data.get("subreddit_name_prefixed", "reddit")
                })

        except Exception as e:
            print("Reddit error:", e)

        return feedback

    # ------------------------------------------------

    def scrape_app_store(self, app_id: str, limit: int = 30):

        feedback = []

        try:
            # Apple customer review RSS feed (JSON)
            response = requests.get(
                f"https://itunes.apple.com/rss/customerreviews/page=1/id={app_id}/sortby=mostrecent/json",
                params={"l": "en", "cc": "us"},
                timeout=20
            )
            response.raise_for_status()
            feed = response.json().get("feed", {})
            entries = feed.get("entry", [])
            # First entry can be app metadata; keep only review-like entries.
            review_entries = [e for e in entries if "content" in e and "updated" in e][:limit]

            for entry in review_entries:
                content = entry.get("content", {}).get("label", "")
                if not content:
                    continue
                feedback.append({
                    "source": "app_store",
                    "text": content,
                    "timestamp": entry.get("updated", {}).get("label", ""),
                    "product": app_id
                })

        except Exception as e:
            print("App Store error:", e)

        return feedback

    # ------------------------------------------------

    def _extract_keywords(self, query: str) -> List[str]:
        stop = {
            "the", "a", "an", "and", "or", "to", "for", "of", "in", "on",
            "with", "is", "are", "be", "we", "our", "you", "your", "want",
            "improve", "customer", "customers", "experience", "feedback"
        }
        clean_tokens = []
        for token in query.lower().replace(",", " ").replace(".", " ").split():
            t = "".join(ch for ch in token if ch.isalnum())
            if t and t not in stop and len(t) > 2:
                clean_tokens.append(t)
        return clean_tokens[:6]

    def _guess_app_id(self, query: str) -> str:
        q = query.lower()
        if "spotify" in q:
            return "com.spotify.music"
        if "whatsapp" in q:
            return "com.whatsapp"
        if "instagram" in q:
            return "com.instagram.android"
        return "com.spotify.music"

    def _guess_ios_app_id(self, query: str) -> str:
        q = query.lower()
        if "spotify" in q:
            return "324684580"
        if "whatsapp" in q:
            return "310633997"
        if "instagram" in q:
            return "389801252"
        return "324684580"

    def collect_feedback(self, query: str, limit: int = 20, survey_id: str = ""):

        all_feedback = []
        keywords = self._extract_keywords(query)
        search_query = " ".join(keywords) if keywords else query
        app_id = self._guess_app_id(query)
        ios_app_id = self._guess_ios_app_id(query)

        play = self.scrape_google_play(app_id, limit)
        twitter = self.scrape_twitter(search_query, limit)
        reddit = self.scrape_reddit(search_query, limit)
        app_store = self.scrape_app_store(ios_app_id, limit)
        tickets = self.simulate_support_tickets()

        all_feedback.extend(play)
        all_feedback.extend(twitter)
        all_feedback.extend(reddit)
        all_feedback.extend(app_store)
        all_feedback.extend(tickets)

        effective_survey_id = survey_id or f"scrape-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

        for f in all_feedback:
            feedback_doc = {
                "survey_id": effective_survey_id,
                "query": search_query,
                "source": f.get("source"),
                "text": f.get("text", ""),
                "timestamp": f.get("timestamp", datetime.utcnow().isoformat()),
                "product": f.get("product")
            }
            memory.store_feedback(feedback_doc)

        return {
            "survey_id": effective_survey_id,
            "query": search_query,
            "total_feedback": len(all_feedback),
            "google_play": len(play),
            "twitter": len(twitter),
            "reddit": len(reddit),
            "app_store": len(app_store),
            "tickets": len(tickets)
        }


scraper = MultiSourceScraper()
