"""
Shared pytest fixtures and configuration for all tests.
"""
import asyncio
from datetime import datetime, timedelta
from typing import AsyncGenerator, Dict, List
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from faker import Faker

from src.models.call_guide import CallGuide, Section, Question, FollowUpTrigger
from src.models.interview import (
    Interview,
    InterviewStatus,
    InterviewResponse,
)
from src.intelligence.llm_provider import LLMProvider
from src.voice_engine.stt import STTProvider
from src.voice_engine.tts import TTSProvider


# Initialize faker for generating test data
fake = Faker()


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ==================== Mock External Services ====================


@pytest.fixture
def mock_llm_provider() -> AsyncMock:
    """Mock LLM provider for testing without API calls."""
    mock = AsyncMock(spec=LLMProvider)

    # Default response for generate method
    mock.generate.return_value = "This is a mock LLM response."

    # Default response for analyze_sentiment
    mock.analyze_sentiment.return_value = {
        "sentiment": "positive",
        "confidence": 0.85,
        "reasoning": "The response shows positive sentiment."
    }

    return mock


@pytest.fixture
def mock_stt_provider() -> AsyncMock:
    """Mock STT provider for testing without API calls."""
    mock = AsyncMock(spec=STTProvider)

    # Default transcription
    mock.transcribe.return_value = "This is a mock transcription."
    mock.start_stream.return_value = None
    mock.stop_stream.return_value = None

    return mock


@pytest.fixture
def mock_tts_provider() -> AsyncMock:
    """Mock TTS provider for testing without API calls."""
    mock = AsyncMock(spec=TTSProvider)

    # Default audio bytes
    mock.synthesize.return_value = b"mock_audio_data"
    mock.synthesize_stream.return_value = AsyncMock()

    return mock


# ==================== Test Data Fixtures ====================


@pytest.fixture
def sample_question() -> Question:
    """Generate a sample interview question."""
    return Question(
        text="How satisfied are you with our product?",
        required=True,
    )


@pytest.fixture
def sample_call_guide_section(sample_question: Question) -> Section:
    """Generate a sample call guide section."""
    return Section(
        name="Product Satisfaction",
        description="Assess overall satisfaction",
        questions=[sample_question],
        order=1
    )


@pytest.fixture
def sample_call_guide(sample_call_guide_section: Section) -> CallGuide:
    """Generate a sample call guide."""
    return CallGuide(
        name="Product Feedback Interview",
        research_objective="Understand user satisfaction and pain points",
        sections=[sample_call_guide_section],
        opening_script="Hello, thank you for joining us today.",
        closing_script="Thank you for your valuable feedback.",
        consent_script="Do you consent to this interview being recorded?",
    )


@pytest.fixture
def sample_interview_response() -> InterviewResponse:
    """Generate a sample interview response."""
    return InterviewResponse(
        response_id=str(uuid4()),
        question_id=str(uuid4()),
        response_text="I really like the product, but it could be better.",
        response_audio_url="https://example.com/audio/response1.mp3",
        transcription_confidence=0.95,
        response_duration=5.2,
        timestamp=datetime.utcnow(),
        sentiment="positive",
        sentiment_confidence=0.8,
        quality_score=0.7,
        follow_up_actions=[],
        metadata={}
    )


@pytest.fixture
def sample_interview(sample_call_guide: CallGuide) -> Interview:
    """Generate a sample interview."""
    return Interview(
        interview_id=str(uuid4()),
        call_guide_id=sample_call_guide.call_guide_id,
        call_guide_version=sample_call_guide.version,
        respondent_id=str(uuid4()),
        respondent_name=fake.name(),
        respondent_email=fake.email(),
        respondent_phone=fake.phone_number(),
        status=InterviewStatus.SCHEDULED,
        scheduled_at=datetime.utcnow() + timedelta(hours=1),
        responses=[],
        metadata={},
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


@pytest.fixture
def completed_interview(
    sample_interview: Interview,
    sample_interview_response: InterviewResponse
) -> Interview:
    """Generate a completed interview with responses."""
    interview = sample_interview.model_copy()
    interview.status = InterviewStatus.COMPLETED
    interview.started_at = datetime.utcnow() - timedelta(minutes=30)
    interview.completed_at = datetime.utcnow()
    interview.responses = [sample_interview_response]
    interview.completion_percentage = 100.0
    interview.engagement_score = 0.85

    return interview


# ==================== Utility Fixtures ====================


@pytest.fixture
def sample_audio_data() -> bytes:
    """Generate sample audio data for testing."""
    # Simple mock audio data (in reality, would be WAV or MP3 bytes)
    return b"RIFF" + b"\x00" * 1000  # Mock WAV file


@pytest.fixture
def sample_nlu_analysis() -> Dict:
    """Generate sample NLU analysis results."""
    return {
        "entities": [
            {
                "type": "product",
                "value": "mobile app",
                "confidence": 0.9,
                "text_span": "mobile app"
            }
        ],
        "emotions": {
            "primary_emotion": "satisfaction",
            "intensity": 0.7,
            "emotions": [
                {"type": "satisfaction", "intensity": 0.7},
                {"type": "enthusiasm", "intensity": 0.4}
            ]
        },
        "topics": [
            {
                "name": "user_experience",
                "keywords": ["interface", "usability", "design"],
                "relevance": 0.85
            }
        ],
        "intent": {
            "primary_intent": "provide_feedback",
            "sub_intent": "express_satisfaction",
            "completeness": 0.8
        },
        "semantic_analysis": {
            "key_concepts": ["ease of use", "visual design"],
            "complexity_score": 0.6,
            "information_density": 0.7
        }
    }


@pytest.fixture
def sample_quality_metrics() -> Dict:
    """Generate sample quality metrics."""
    return {
        "engagement_score": 0.85,
        "completion_rate": 0.92,
        "response_quality": 0.78,
        "stt_accuracy": 0.96,
        "response_latency": 450,
        "error_rate": 0.02
    }


# ==================== Database Fixtures (for future use) ====================


@pytest.fixture
async def db_session():
    """
    Placeholder for database session fixture.
    Implement when database integration is added.
    """
    # TODO: Set up test database session
    # For now, tests will use in-memory data structures
    pass


# ==================== API Test Fixtures ====================


@pytest.fixture
def api_headers() -> Dict[str, str]:
    """Generate standard API headers."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json"
    }


# ==================== Helper Functions ====================


def generate_mock_interviews(count: int, call_guide: CallGuide) -> List[Interview]:
    """Generate multiple mock interviews for testing."""
    interviews = []
    for _ in range(count):
        interview = Interview(
            interview_id=str(uuid4()),
            call_guide_id=call_guide.call_guide_id,
            call_guide_version=call_guide.version,
            respondent_id=str(uuid4()),
            respondent_name=fake.name(),
            respondent_email=fake.email(),
            respondent_phone=fake.phone_number(),
            status=InterviewStatus.COMPLETED,
            scheduled_at=datetime.utcnow() - timedelta(hours=48),
            started_at=datetime.utcnow() - timedelta(hours=24),
            completed_at=datetime.utcnow() - timedelta(hours=23),
            responses=[],
            completion_percentage=100.0,
            engagement_score=fake.random.uniform(0.5, 1.0),
            metadata={},
            created_at=datetime.utcnow() - timedelta(hours=48),
            updated_at=datetime.utcnow() - timedelta(hours=23)
        )
        interviews.append(interview)

    return interviews


# Export helper function for use in tests
__all__ = ['generate_mock_interviews']
