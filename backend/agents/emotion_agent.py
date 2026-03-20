"""
KAREEM AI — Emotion Agent
Real-time emotion detection from user text.
Adapts Kareem's tone and response style accordingly.
"""

import logging
import re
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class EmotionAgent:
    """
    Multi-dimensional emotion detection:
    - Valence: positive / negative / neutral
    - Arousal: calm / excited / agitated
    - Specific emotions: happy, sad, frustrated, anxious, angry, curious...
    - Urgency detection
    
    Architecture: Rule-based (fast) → Transformer model (accurate, optional)
    """

    EMOTION_PATTERNS = {
        "frustrated": {
            "keywords": ["ugh", "argh", "this sucks", "not working", "broken", "useless",
                        "why won't", "can't get", "doesn't work", "keeps failing",
                        "so annoying", "ridiculous", "hate this"],
            "emojis": ["😤", "😠", "🤦", "😞"],
            "weight": 1.2,
        },
        "happy": {
            "keywords": ["great", "perfect", "love it", "awesome", "amazing", "fantastic",
                        "excellent", "so good", "wonderful", "brilliant", "thank you",
                        "works perfectly", "you're amazing"],
            "emojis": ["😊", "😄", "🎉", "❤️", "👍", "✨"],
            "weight": 1.0,
        },
        "anxious": {
            "keywords": ["worried", "scared", "nervous", "anxious", "panic", "emergency",
                        "help me", "urgent", "asap", "not sure what to do",
                        "going wrong", "disaster", "crisis"],
            "emojis": ["😰", "😨", "😱", "🆘"],
            "weight": 1.3,
        },
        "curious": {
            "keywords": ["how does", "why does", "what is", "explain", "tell me about",
                        "interesting", "i wonder", "curious about", "learn",
                        "what if", "show me", "teach"],
            "emojis": ["🤔", "💭", "🧐"],
            "weight": 0.8,
        },
        "tired": {
            "keywords": ["tired", "exhausted", "sleepy", "drained", "burned out",
                        "overwhelmed", "so much work", "can't keep up", "too much"],
            "emojis": ["😴", "😪", "🥱"],
            "weight": 1.0,
        },
        "excited": {
            "keywords": ["can't wait", "so excited", "amazing", "let's go", "finally",
                        "yes!", "awesome", "incredible", "this is great", "love this"],
            "emojis": ["🚀", "⚡", "🔥", "🎊", "🙌"],
            "weight": 0.9,
        },
        "sad": {
            "keywords": ["sad", "unhappy", "disappointed", "upset", "unfortunate",
                        "bad day", "things going wrong", "nothing works", "hopeless"],
            "emojis": ["😢", "😞", "💔", "😔"],
            "weight": 1.1,
        },
        "angry": {
            "keywords": ["angry", "furious", "livid", "outraged", "pissed",
                        "this is bullshit", "unacceptable", "completely wrong"],
            "emojis": ["😡", "🤬", "💢"],
            "weight": 1.4,
        },
    }

    URGENCY_SIGNALS = {
        "high": ["urgent", "asap", "emergency", "immediately", "critical", "now!", "help!",
                 "crisis", "serious problem", "not working at all", "!!"],
        "medium": ["need this soon", "today", "by end of day", "important", "please help",
                   "stuck", "blocked"],
        "low": ["when you can", "no rush", "eventually", "just curious", "sometime"],
    }

    TONE_ADJUSTMENTS = {
        "frustrated": {"tone": "calm", "empathy": "high", "directness": "high"},
        "happy":      {"tone": "warm",   "empathy": "medium", "directness": "medium"},
        "anxious":    {"tone": "reassuring", "empathy": "high", "directness": "high"},
        "curious":    {"tone": "enthusiastic", "empathy": "low", "directness": "medium"},
        "tired":      {"tone": "gentle", "empathy": "high", "directness": "high"},
        "excited":    {"tone": "energetic", "empathy": "low", "directness": "low"},
        "sad":        {"tone": "warm", "empathy": "high", "directness": "low"},
        "angry":      {"tone": "calm", "empathy": "high", "directness": "high"},
        "neutral":    {"tone": "professional", "empathy": "low", "directness": "medium"},
    }

    async def analyze(self, text: str) -> Tuple[str, float]:
        """
        Analyze text and return (emotion, confidence).
        Fast rule-based analysis — swap in transformer model for production.
        """
        emotion, confidence = self._rule_based_classify(text)
        return emotion, confidence

    def _rule_based_classify(self, text: str) -> Tuple[str, float]:
        """Rule-based emotion classification."""
        text_lower = text.lower()
        scores: Dict[str, float] = {}

        for emotion, data in self.EMOTION_PATTERNS.items():
            score = 0.0
            weight = data.get("weight", 1.0)

            # Keyword matching
            for keyword in data["keywords"]:
                if keyword in text_lower:
                    score += 1.0 * weight

            # Emoji detection
            for emoji in data.get("emojis", []):
                if emoji in text:
                    score += 1.5 * weight  # emojis are strong signals

            # Exclamation marks amplify emotions
            exclamation_count = text.count("!")
            if score > 0 and exclamation_count:
                score *= 1.0 + (exclamation_count * 0.1)

            if score > 0:
                scores[emotion] = score

        if not scores:
            return "neutral", 0.5

        # Normalize
        total = sum(scores.values())
        top_emotion = max(scores, key=scores.__getitem__)
        confidence = min(scores[top_emotion] / total * 1.5, 0.98)

        return top_emotion, round(confidence, 2)

    def detect_urgency(self, text: str) -> str:
        """Detect urgency level: high | medium | low | none."""
        text_lower = text.lower()
        for level in ["high", "medium", "low"]:
            for signal in self.URGENCY_SIGNALS[level]:
                if signal in text_lower:
                    return level
        return "none"

    def get_tone_adjustment(self, emotion: str) -> Dict:
        """Get recommended tone adjustments for detected emotion."""
        return self.TONE_ADJUSTMENTS.get(emotion, self.TONE_ADJUSTMENTS["neutral"])

    def get_empathetic_opener(self, emotion: str) -> Optional[str]:
        """Get an empathetic opening phrase to prefix responses."""
        openers = {
            "frustrated": "I can hear that this is frustrating — let me help fix this right away.",
            "anxious":    "I understand this feels urgent. Let's work through it together.",
            "sad":        "I'm sorry you're going through a tough time. I'm here to help.",
            "angry":      "I understand your frustration. Let me address this directly.",
            "tired":      "Sounds like you've had a long day. Let me make this as easy as possible.",
        }
        return openers.get(emotion)

    def analyze_conversation_sentiment_trend(
        self, messages: List[Dict]
    ) -> Dict:
        """Analyze sentiment trend across a conversation."""
        if not messages:
            return {"trend": "stable", "overall": "neutral"}

        user_messages = [m["content"] for m in messages if m.get("role") == "user"]
        if not user_messages:
            return {"trend": "stable", "overall": "neutral"}

        sentiments = []
        for msg in user_messages[-10:]:  # Last 10 user messages
            emotion, conf = self._rule_based_classify(msg)
            positive = emotion in {"happy", "excited", "curious"}
            negative = emotion in {"frustrated", "angry", "sad", "anxious"}
            sentiments.append(1 if positive else (-1 if negative else 0))

        if not sentiments:
            return {"trend": "stable", "overall": "neutral"}

        avg = sum(sentiments) / len(sentiments)
        first_half_avg = sum(sentiments[:len(sentiments)//2 or 1]) / (len(sentiments)//2 or 1)
        second_half_avg = sum(sentiments[len(sentiments)//2:]) / max(len(sentiments) - len(sentiments)//2, 1)

        diff = second_half_avg - first_half_avg
        trend = "improving" if diff > 0.2 else ("declining" if diff < -0.2 else "stable")
        overall = "positive" if avg > 0.2 else ("negative" if avg < -0.2 else "neutral")

        return {
            "trend": trend,
            "overall": overall,
            "score": round(avg, 2),
            "message_count": len(sentiments),
        }
