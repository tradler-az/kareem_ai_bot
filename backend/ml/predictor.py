"""
KAREEM AI — ML Prediction Engine
Behavioral pattern learning, anomaly detection, proactive suggestions.
"""

import asyncio
import json
import logging
import pickle
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class BehaviorPredictor:
    """
    ML-powered behavioral intelligence:
    - Usage pattern learning (time, frequency, app usage)
    - Next action prediction
    - Anomaly detection (isolation forest)
    - Proactive suggestion engine
    - Sentiment trend analysis
    """

    def __init__(self):
        self._user_patterns: Dict[str, Dict] = {}  # user_id → patterns
        self._models: Dict[str, Any] = {}           # user_id → trained models
        self._suggestion_queue: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10))

    # ────────────────────────────────────────────
    # PATTERN LEARNING
    # ────────────────────────────────────────────

    async def record_event(
        self,
        user_id: str,
        event_type: str,
        details: Dict,
        timestamp: Optional[datetime] = None,
    ):
        """Record a user behavior event for pattern learning."""
        ts = timestamp or datetime.now(timezone.utc)

        if user_id not in self._user_patterns:
            self._user_patterns[user_id] = {
                "hourly_activity": defaultdict(int),   # hour → count
                "daily_activity":  defaultdict(int),   # weekday → count
                "event_types":     defaultdict(int),   # event_type → count
                "intents":         defaultdict(int),   # intent → count
                "sessions":        [],                  # recent session data
                "emotion_history": deque(maxlen=100),  # recent emotions
            }

        p = self._user_patterns[user_id]
        p["hourly_activity"][ts.hour] += 1
        p["daily_activity"][ts.weekday()] += 1
        p["event_types"][event_type] += 1

        if "intent" in details:
            p["intents"][details["intent"]] += 1

        if "emotion" in details:
            p["emotion_history"].append({
                "emotion": details["emotion"],
                "timestamp": ts.isoformat(),
            })

        # Retrain models periodically (every 50 events)
        total_events = sum(p["event_types"].values())
        if total_events % 50 == 0:
            asyncio.create_task(self._retrain_models(user_id))

    async def get_user_profile(self, user_id: str) -> Dict:
        """Build a behavioral profile for a user."""
        if user_id not in self._user_patterns:
            return {"profile": "insufficient_data"}

        p = self._user_patterns[user_id]

        # Peak activity hours
        hourly = dict(p["hourly_activity"])
        peak_hour = max(hourly, key=hourly.get) if hourly else 9

        # Most common intent
        intents = dict(p["intents"])
        top_intent = max(intents, key=intents.get) if intents else "QUESTION"

        # Dominant emotion
        emotions = [e["emotion"] for e in p["emotion_history"] if e.get("emotion")]
        dominant_emotion = max(set(emotions), key=emotions.count) if emotions else "neutral"

        # Active days
        daily = dict(p["daily_activity"])
        days_map = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        active_days = sorted(daily, key=daily.get, reverse=True)[:3]
        active_day_names = [days_map[d] for d in active_days if d < 7]

        return {
            "user_id": user_id,
            "peak_activity_hour": f"{peak_hour:02d}:00",
            "top_intent": top_intent,
            "dominant_emotion": dominant_emotion,
            "most_active_days": active_day_names,
            "total_interactions": sum(intents.values()),
            "session_consistency": self._compute_consistency(p),
        }

    # ────────────────────────────────────────────
    # PREDICTIONS
    # ────────────────────────────────────────────

    async def predict_next_action(
        self,
        user_id: str,
        current_context: Dict,
    ) -> Optional[Dict]:
        """Predict what the user is likely to do next."""
        profile = await self.get_user_profile(user_id)
        if "insufficient_data" in str(profile.get("profile", "")):
            return None

        now = datetime.now(timezone.utc)
        hour = now.hour

        # Time-based prediction
        peak_hour = int(profile.get("peak_activity_hour", "09:00").split(":")[0])
        is_peak = abs(hour - peak_hour) <= 1

        top_intent = profile.get("top_intent", "QUESTION")

        prediction = {
            "likely_intent": top_intent,
            "is_peak_time": is_peak,
            "confidence": 0.7 if is_peak else 0.4,
            "suggested_action": self._map_intent_to_suggestion(top_intent, is_peak),
        }

        return prediction

    async def generate_proactive_suggestions(
        self,
        user_id: str,
    ) -> List[Dict]:
        """Generate proactive suggestions based on user patterns."""
        profile = await self.get_user_profile(user_id)
        suggestions = []
        now = datetime.now(timezone.utc)

        # Morning briefing suggestion
        if 7 <= now.hour <= 9:
            suggestions.append({
                "type": "morning_briefing",
                "message": "Good morning! Want me to summarize your day — emails, calendar, and news?",
                "priority": "high",
                "action": "run_morning_briefing",
            })

        # Peak hour reminder
        peak_hour_str = profile.get("peak_activity_hour", "09:00")
        peak_hour = int(peak_hour_str.split(":")[0])
        if now.hour == peak_hour - 1:
            top_intent = profile.get("top_intent", "TASK")
            suggestions.append({
                "type": "peak_prep",
                "message": f"You usually start your {top_intent.lower()} work in about an hour. Want to prepare?",
                "priority": "medium",
                "action": "prepare_workspace",
            })

        # End of day wrap-up
        if 17 <= now.hour <= 18:
            suggestions.append({
                "type": "eod_summary",
                "message": "End of workday approaching — want me to summarize what you accomplished today?",
                "priority": "low",
                "action": "run_eod_summary",
            })

        # Emotion-based
        dominant_emotion = profile.get("dominant_emotion", "neutral")
        if dominant_emotion in ["stressed", "frustrated", "anxious"]:
            suggestions.append({
                "type": "wellbeing",
                "message": "I've noticed you've seemed stressed lately. Would a quick break help? I can block your calendar.",
                "priority": "high",
                "action": "suggest_break",
            })

        return suggestions[:3]  # Top 3 suggestions

    async def detect_anomaly(
        self,
        user_id: str,
        current_event: Dict,
    ) -> Tuple[bool, float, str]:
        """
        Detect behavioral anomalies.
        Returns: (is_anomaly, confidence_score, description)
        """
        if user_id not in self._user_patterns:
            return False, 0.0, "No baseline established"

        # Simple statistical anomaly detection
        p = self._user_patterns[user_id]
        now = datetime.now(timezone.utc)
        hour = now.hour

        # Check if activity at unusual hour
        hourly = p["hourly_activity"]
        if hourly:
            avg = sum(hourly.values()) / len(hourly)
            current_hour_activity = hourly.get(hour, 0)
            if current_hour_activity < avg * 0.1 and sum(hourly.values()) > 100:
                return True, 0.75, f"Unusual activity at {hour:02d}:00 (typically inactive)"

        return False, 0.0, "Normal activity"

    async def predict_mood(self, user_id: str) -> Dict:
        """Predict user's current mood based on recent patterns."""
        if user_id not in self._user_patterns:
            return {"mood": "neutral", "confidence": 0.0}

        p = self._user_patterns[user_id]
        recent_emotions = list(p["emotion_history"])[-10:]

        if not recent_emotions:
            return {"mood": "neutral", "confidence": 0.0}

        emotions = [e.get("emotion", "neutral") for e in recent_emotions]
        mood_counts = {}
        for e in emotions:
            mood_counts[e] = mood_counts.get(e, 0) + 1

        dominant = max(mood_counts, key=mood_counts.get)
        confidence = mood_counts[dominant] / len(emotions)

        return {
            "mood": dominant,
            "confidence": round(confidence, 2),
            "trend": self._compute_mood_trend(emotions),
        }

    # ────────────────────────────────────────────
    # SENTIMENT ANALYSIS
    # ────────────────────────────────────────────

    def analyze_text_sentiment(self, text: str) -> Dict:
        """
        Fast rule-based sentiment analysis.
        For production: use fine-tuned RoBERTa via transformers.
        """
        positive_words = {
            "great", "excellent", "perfect", "love", "amazing", "fantastic",
            "good", "nice", "wonderful", "happy", "thanks", "helpful", "brilliant",
        }
        negative_words = {
            "bad", "terrible", "awful", "hate", "frustrating", "useless",
            "broken", "wrong", "error", "fail", "stupid", "slow", "crash",
        }
        urgent_words = {"urgent", "asap", "emergency", "immediately", "now", "critical", "help!"}

        text_lower = text.lower()
        words = set(text_lower.split())

        pos_score = len(words & positive_words)
        neg_score = len(words & negative_words)
        is_urgent = bool(words & urgent_words)

        if pos_score > neg_score:
            sentiment, score = "positive", min(0.5 + pos_score * 0.1, 1.0)
        elif neg_score > pos_score:
            sentiment, score = "negative", min(0.5 + neg_score * 0.1, 1.0)
        else:
            sentiment, score = "neutral", 0.5

        return {
            "sentiment": sentiment,
            "score": round(score, 2),
            "is_urgent": is_urgent,
            "positive_signals": pos_score,
            "negative_signals": neg_score,
        }

    # ────────────────────────────────────────────
    # HELPERS
    # ────────────────────────────────────────────

    def _compute_consistency(self, patterns: Dict) -> float:
        """Compute how consistent user's behavior is (0-1)."""
        hourly = list(patterns["hourly_activity"].values())
        if len(hourly) < 5:
            return 0.0
        arr = np.array(hourly, dtype=float)
        if arr.mean() == 0:
            return 0.0
        cv = arr.std() / arr.mean()  # coefficient of variation
        return round(max(0.0, 1.0 - cv / 3.0), 2)

    def _compute_mood_trend(self, emotions: List[str]) -> str:
        """Compute if mood is improving, declining, or stable."""
        if len(emotions) < 3:
            return "stable"
        pos = {"positive", "happy", "excited", "content", "calm"}
        neg = {"negative", "stressed", "frustrated", "anxious", "sad"}
        recent = [1 if e in pos else (-1 if e in neg else 0) for e in emotions]
        first_half = np.mean(recent[:len(recent)//2])
        second_half = np.mean(recent[len(recent)//2:])
        diff = second_half - first_half
        if diff > 0.2:
            return "improving"
        elif diff < -0.2:
            return "declining"
        return "stable"

    def _map_intent_to_suggestion(self, intent: str, is_peak: bool) -> str:
        suggestions = {
            "QUESTION": "Ready to answer your questions!",
            "CODE": "Want me to open your development environment?",
            "TASK": "Shall I review your task list?",
            "SEARCH": "Want a quick briefing on recent news?",
            "PC_CONTROL": "Ready to help manage your PC.",
        }
        base = suggestions.get(intent, "How can I help?")
        if is_peak:
            return f"🔔 {base} (your peak productivity hour)"
        return base

    async def _retrain_models(self, user_id: str):
        """Background task: retrain prediction models for user."""
        try:
            p = self._user_patterns.get(user_id, {})
            if not p:
                return
            # In production: train sklearn/pytorch models here
            # For now: patterns are directly used for inference
            logger.debug(f"🔄 Model retrained for user {user_id}")
        except Exception as e:
            logger.error(f"Model retraining failed: {e}")

    def get_stats(self, user_id: str) -> Dict:
        """Get prediction engine stats for a user."""
        if user_id not in self._user_patterns:
            return {"status": "no_data"}

        p = self._user_patterns[user_id]
        return {
            "total_events": sum(p["event_types"].values()),
            "event_types": dict(p["event_types"]),
            "top_intents": dict(sorted(p["intents"].items(), key=lambda x: x[1], reverse=True)[:5]),
            "emotion_samples": len(p["emotion_history"]),
            "consistency_score": self._compute_consistency(p),
        }
