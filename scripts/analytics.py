"""
Analytics Service for Hotel Chatbot
Author: Cavin Otieno
Description: Tracks and analyzes conversation insights and user interactions.
             Integrates with SQLite database for persistent storage.
"""

import json
import logging
import os
from collections import defaultdict
from datetime import datetime, timedelta

from flask import session

logger = logging.getLogger(__name__)

# Try to import database module
try:
    from scripts.database import get_analytics_summary as db_get_analytics_summary
    from scripts.database import save_analytics as db_save_analytics

    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    logger.warning("Database module not available, using in-memory storage only")


class AnalyticsService:
    """In-memory analytics tracking for chatbot conversations."""

    def __init__(self):
        # In-memory storage (use Redis/DB in production)
        self.conversations = []
        self.sentiment_data = defaultdict(int)
        self.language_data = defaultdict(int)
        self.top_queries = defaultdict(int)
        self.escalation_count = 0
        self.total_messages = 0
        self.active_users = set()
        self.daily_stats = defaultdict(
            lambda: {"conversations": 0, "messages": 0, "escalations": 0}
        )

        # Load existing data if available
        self._load_data()
        logger.info("Analytics service initialized")

    def _load_data(self):
        """Load analytics data from file."""
        analytics_file = "data/analytics.json"
        if os.path.exists(analytics_file):
            try:
                with open(analytics_file, "r") as f:
                    data = json.load(f)
                    self.conversations = data.get("conversations", [])
                    self.sentiment_data = defaultdict(
                        int, data.get("sentiment_data", {})
                    )
                    self.language_data = defaultdict(int, data.get("language_data", {}))
                    self.top_queries = defaultdict(int, data.get("top_queries", {}))
                    self.escalation_count = data.get("escalation_count", 0)
                    self.total_messages = data.get("total_messages", 0)
            except Exception as e:
                logger.error(f"Failed to load analytics: {e}")

    def _save_data(self):
        """Save analytics data to file."""
        try:
            os.makedirs("data", exist_ok=True)
            data = {
                "conversations": self.conversations[-1000:],  # Keep last 1000
                "sentiment_data": dict(self.sentiment_data),
                "language_data": dict(self.language_data),
                "top_queries": dict(self.top_queries),
                "escalation_count": self.escalation_count,
                "total_messages": self.total_messages,
                "last_updated": datetime.now().isoformat(),
            }
            with open("data/analytics.json", "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save analytics: {e}")

    def track_message(
        self, user_id, query, response, sentiment, language, response_time_ms=0
    ):
        """Track a conversation message."""
        self.total_messages += 1
        self.sentiment_data[sentiment] += 1
        self.language_data[language] += 1

        # Track top queries
        query_words = query.lower().split()[:3]
        query_key = " ".join(query_words)
        self.top_queries[query_key] += 1

        # Track escalations
        if sentiment == "escalate":
            self.escalation_count += 1

        # Track daily stats
        today = datetime.now().date().isoformat()
        self.daily_stats[today]["messages"] += 1

        # Add to conversations
        self.conversations.append(
            {
                "user_id": user_id,
                "query": query[:200],
                "sentiment": sentiment,
                "language": language,
                "timestamp": datetime.now().isoformat(),
            }
        )

        # Track active user
        self.active_users.add(user_id)

        # Save to database if available
        if DATABASE_AVAILABLE:
            try:
                session_id = (
                    session.get("session_id", "unknown") if session else "unknown"
                )
                db_save_analytics(
                    session_id,
                    user_id,
                    query,
                    response,
                    sentiment,
                    language,
                    response_time_ms,
                )
            except Exception as e:
                logger.warning(f"Failed to save analytics to database: {e}")

        # Save periodically
        if self.total_messages % 10 == 0:
            self._save_data()

    def start_conversation(self, user_id):
        """Mark the start of a new conversation."""
        today = datetime.now().date().isoformat()
        self.daily_stats[today]["conversations"] += 1
        self.active_users.add(user_id)

    def get_dashboard_data(self):
        """Get analytics dashboard data."""
        # Get last 7 days of data
        last_7_days = []
        for i in range(7):
            date = (datetime.now() - timedelta(days=i)).date().isoformat()
            last_7_days.append(
                {
                    "date": date,
                    **self.daily_stats.get(
                        date, {"conversations": 0, "messages": 0, "escalations": 0}
                    ),
                }
            )

        # Get top queries (sorted by count)
        top_queries_list = sorted(
            self.top_queries.items(), key=lambda x: x[1], reverse=True
        )[:10]

        # Calculate sentiment percentages
        total_sentiments = sum(self.sentiment_data.values()) or 1
        sentiment_percentages = {
            sentiment: (count / total_sentiments) * 100
            for sentiment, count in self.sentiment_data.items()
        }

        # Calculate language percentages
        total_languages = sum(self.language_data.values()) or 1
        language_percentages = {
            lang: (count / total_languages) * 100
            for lang, count in self.language_data.items()
        }

        return {
            "summary": {
                "total_conversations": len(self.conversations),
                "total_messages": self.total_messages,
                "total_escalations": self.escalation_count,
                "active_users": len(self.active_users),
                "avg_messages_per_conversation": (
                    round(self.total_messages / len(self.conversations), 1)
                    if self.conversations
                    else 0
                ),
                "escalation_rate": (
                    round((self.escalation_count / self.total_messages) * 100, 1)
                    if self.total_messages
                    else 0
                ),
            },
            "sentiment_breakdown": {
                "data": dict(self.sentiment_data),
                "percentages": sentiment_percentages,
            },
            "language_breakdown": {
                "data": dict(self.language_data),
                "percentages": language_percentages,
            },
            "top_queries": [{"query": q, "count": c} for q, c in top_queries_list],
            "daily_trends": list(reversed(last_7_days)),
            "generated_at": datetime.now().isoformat(),
        }


# Global instance
analytics_service = AnalyticsService()


def get_analytics_service():
    """Get the analytics service instance."""
    return analytics_service
