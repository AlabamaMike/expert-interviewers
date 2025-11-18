"""
Unit tests for Interview models
"""
import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError
from uuid import uuid4

from src.models.interview import (
    InterviewStatus,
    ResponseSentiment,
    InterviewResponse,
    TranscriptEntry,
    InterviewTranscript,
    EngagementMetrics,
    QualityMetrics,
)


class TestInterviewStatus:
    """Test InterviewStatus enum"""

    def test_all_statuses_exist(self):
        """Test all expected statuses are defined"""
        assert InterviewStatus.SCHEDULED == "scheduled"
        assert InterviewStatus.IN_PROGRESS == "in_progress"
        assert InterviewStatus.COMPLETED == "completed"
        assert InterviewStatus.FAILED == "failed"
        assert InterviewStatus.CANCELLED == "cancelled"
        assert InterviewStatus.NO_SHOW == "no_show"

    def test_status_values_are_strings(self):
        """Test status values are strings"""
        for status in InterviewStatus:
            assert isinstance(status.value, str)


class TestResponseSentiment:
    """Test ResponseSentiment enum"""

    def test_all_sentiments_exist(self):
        """Test all expected sentiments are defined"""
        assert ResponseSentiment.VERY_POSITIVE == "very_positive"
        assert ResponseSentiment.POSITIVE == "positive"
        assert ResponseSentiment.NEUTRAL == "neutral"
        assert ResponseSentiment.NEGATIVE == "negative"
        assert ResponseSentiment.VERY_NEGATIVE == "very_negative"

    def test_sentiment_values_are_strings(self):
        """Test sentiment values are strings"""
        for sentiment in ResponseSentiment:
            assert isinstance(sentiment.value, str)


class TestInterviewResponse:
    """Test InterviewResponse model"""

    def test_interview_response_creation(self):
        """Test creating a basic InterviewResponse"""
        response = InterviewResponse(
            interview_id=str(uuid4()),
            question_id=str(uuid4()),
            section_name="Introduction",
            question_text="How are you?",
            response_text="I'm doing well, thank you!",
        )

        assert response.response_id  # Should be auto-generated
        assert response.interview_id
        assert response.question_text == "How are you?"
        assert response.response_text == "I'm doing well, thank you!"
        assert response.section_name == "Introduction"

    def test_interview_response_with_full_data(self):
        """Test creating InterviewResponse with all fields"""
        now = datetime.utcnow()
        response = InterviewResponse(
            interview_id=str(uuid4()),
            question_id=str(uuid4()),
            section_name="Main Questions",
            question_text="What do you think?",
            response_text="It's great!",
            response_audio_url="https://example.com/audio.mp3",
            asked_at=now,
            answered_at=now + timedelta(seconds=5),
            response_time_seconds=5.2,
            sentiment=ResponseSentiment.POSITIVE,
            confidence_score=0.9,
            key_phrases=["great", "love it"],
            themes=["satisfaction", "enthusiasm"],
            information_density=0.8,
            is_follow_up=True,
            parent_response_id=str(uuid4()),
            follow_up_count=2,
            generated_follow_ups=["Why do you think that?"],
            is_complete=True,
            requires_clarification=False,
            flags=["high_value"],
        )

        assert response.sentiment == ResponseSentiment.POSITIVE
        assert response.confidence_score == 0.9
        assert len(response.key_phrases) == 2
        assert len(response.themes) == 2
        assert response.is_follow_up
        assert response.follow_up_count == 2

    def test_interview_response_defaults(self):
        """Test InterviewResponse default values"""
        response = InterviewResponse(
            interview_id="test",
            question_id="test",
            section_name="test",
            question_text="test",
            response_text="test",
        )

        assert response.response_audio_url is None
        assert response.sentiment is None
        assert response.confidence_score is None
        assert response.key_phrases == []
        assert response.themes == []
        assert response.information_density is None
        assert not response.is_follow_up
        assert response.parent_response_id is None
        assert response.follow_up_count == 0
        assert response.generated_follow_ups == []
        assert response.is_complete
        assert not response.requires_clarification
        assert response.flags == []

    def test_interview_response_auto_generates_id(self):
        """Test that response_id is auto-generated"""
        response1 = InterviewResponse(
            interview_id="test",
            question_id="test",
            section_name="test",
            question_text="test",
            response_text="test",
        )
        response2 = InterviewResponse(
            interview_id="test",
            question_id="test",
            section_name="test",
            question_text="test",
            response_text="test",
        )

        assert response1.response_id != response2.response_id

    def test_interview_response_confidence_score_validation(self):
        """Test confidence_score must be between 0 and 1"""
        # Valid values
        InterviewResponse(
            interview_id="test",
            question_id="test",
            section_name="test",
            question_text="test",
            response_text="test",
            confidence_score=0.5,
        )

        # Invalid values should raise ValidationError
        with pytest.raises(ValidationError):
            InterviewResponse(
                interview_id="test",
                question_id="test",
                section_name="test",
                question_text="test",
                response_text="test",
                confidence_score=1.5,  # Too high
            )

        with pytest.raises(ValidationError):
            InterviewResponse(
                interview_id="test",
                question_id="test",
                section_name="test",
                question_text="test",
                response_text="test",
                confidence_score=-0.1,  # Too low
            )


class TestTranscriptEntry:
    """Test TranscriptEntry model"""

    def test_transcript_entry_creation(self):
        """Test creating a basic TranscriptEntry"""
        entry = TranscriptEntry(
            speaker="agent",
            text="Hello, how are you today?",
        )

        assert entry.speaker == "agent"
        assert entry.text == "Hello, how are you today?"
        assert entry.timestamp  # Auto-generated
        assert entry.confidence is None
        assert entry.duration_seconds is None

    def test_transcript_entry_with_all_fields(self):
        """Test TranscriptEntry with all fields"""
        now = datetime.utcnow()
        entry = TranscriptEntry(
            timestamp=now,
            speaker="respondent",
            text="I'm doing great!",
            confidence=0.95,
            duration_seconds=2.5,
        )

        assert entry.timestamp == now
        assert entry.speaker == "respondent"
        assert entry.confidence == 0.95
        assert entry.duration_seconds == 2.5


class TestInterviewTranscript:
    """Test InterviewTranscript model"""

    def test_interview_transcript_creation(self):
        """Test creating an InterviewTranscript"""
        transcript = InterviewTranscript(
            interview_id=str(uuid4()),
        )

        assert transcript.interview_id
        assert transcript.entries == []
        assert transcript.total_duration_seconds == 0
        assert transcript.word_count == 0
        assert transcript.agent_talk_time_seconds == 0
        assert transcript.respondent_talk_time_seconds == 0

    def test_interview_transcript_with_entries(self):
        """Test InterviewTranscript with entries"""
        entries = [
            TranscriptEntry(speaker="agent", text="Hello"),
            TranscriptEntry(speaker="respondent", text="Hi there"),
        ]

        transcript = InterviewTranscript(
            interview_id=str(uuid4()),
            entries=entries,
            total_duration_seconds=10.5,
            word_count=4,
            agent_talk_time_seconds=2.0,
            respondent_talk_time_seconds=8.5,
        )

        assert len(transcript.entries) == 2
        assert transcript.total_duration_seconds == 10.5
        assert transcript.word_count == 4


class TestEngagementMetrics:
    """Test EngagementMetrics model"""

    def test_engagement_metrics_creation(self):
        """Test creating EngagementMetrics"""
        metrics = EngagementMetrics()

        assert metrics.avg_response_length == 0
        assert metrics.avg_response_time == 0
        assert metrics.enthusiasm_score == 0
        assert metrics.hesitation_count == 0
        assert metrics.interruption_count == 0
        assert metrics.silence_count == 0
        assert metrics.overall_engagement == 0

    def test_engagement_metrics_with_values(self):
        """Test EngagementMetrics with values"""
        metrics = EngagementMetrics(
            avg_response_length=50.5,
            avg_response_time=3.2,
            enthusiasm_score=0.8,
            hesitation_count=2,
            interruption_count=1,
            silence_count=3,
            overall_engagement=0.75,
        )

        assert metrics.avg_response_length == 50.5
        assert metrics.enthusiasm_score == 0.8
        assert metrics.hesitation_count == 2
        assert metrics.overall_engagement == 0.75

    def test_engagement_metrics_score_validation(self):
        """Test enthusiasm_score and overall_engagement validation"""
        # Valid values
        EngagementMetrics(enthusiasm_score=0.5, overall_engagement=0.5)

        # Invalid values
        with pytest.raises(ValidationError):
            EngagementMetrics(enthusiasm_score=1.5)

        with pytest.raises(ValidationError):
            EngagementMetrics(enthusiasm_score=-0.1)

        with pytest.raises(ValidationError):
            EngagementMetrics(overall_engagement=1.5)

        with pytest.raises(ValidationError):
            EngagementMetrics(overall_engagement=-0.1)


class TestQualityMetrics:
    """Test QualityMetrics model"""

    def test_quality_metrics_creation(self):
        """Test creating QualityMetrics"""
        metrics = QualityMetrics(
            completion_percentage=0.8,
            questions_asked=10,
        )

        assert metrics.completion_percentage == 0.8
        assert metrics.questions_asked == 10

    def test_quality_metrics_completion_validation(self):
        """Test completion_percentage validation"""
        # Valid values
        QualityMetrics(completion_percentage=0.0, questions_asked=0)
        QualityMetrics(completion_percentage=1.0, questions_asked=10)
        QualityMetrics(completion_percentage=0.5, questions_asked=5)

        # Invalid values
        with pytest.raises(ValidationError):
            QualityMetrics(completion_percentage=1.5, questions_asked=10)

        with pytest.raises(ValidationError):
            QualityMetrics(completion_percentage=-0.1, questions_asked=10)


class TestModelSerialization:
    """Test model serialization/deserialization"""

    def test_interview_response_to_dict(self):
        """Test converting InterviewResponse to dict"""
        response = InterviewResponse(
            interview_id="test",
            question_id="test",
            section_name="test",
            question_text="test",
            response_text="test",
            sentiment=ResponseSentiment.POSITIVE,
        )

        data = response.model_dump()
        assert isinstance(data, dict)
        assert data["question_text"] == "test"
        assert data["sentiment"] == "positive"

    def test_interview_response_from_dict(self):
        """Test creating InterviewResponse from dict"""
        data = {
            "response_id": str(uuid4()),
            "interview_id": "test",
            "question_id": "test",
            "section_name": "test",
            "question_text": "test",
            "response_text": "test",
            "sentiment": "positive",
        }

        response = InterviewResponse(**data)
        assert response.question_text == "test"
        assert response.sentiment == ResponseSentiment.POSITIVE

    def test_transcript_entry_json_serialization(self):
        """Test JSON serialization of TranscriptEntry"""
        entry = TranscriptEntry(
            speaker="agent",
            text="Hello",
            confidence=0.95,
        )

        json_str = entry.model_dump_json()
        assert isinstance(json_str, str)
        assert "agent" in json_str
        assert "Hello" in json_str

    def test_engagement_metrics_json_round_trip(self):
        """Test JSON round trip for EngagementMetrics"""
        metrics = EngagementMetrics(
            avg_response_length=50.0,
            enthusiasm_score=0.8,
            overall_engagement=0.75,
        )

        # Convert to JSON and back
        json_str = metrics.model_dump_json()
        restored = EngagementMetrics.model_validate_json(json_str)

        assert restored.avg_response_length == 50.0
        assert restored.enthusiasm_score == 0.8
        assert restored.overall_engagement == 0.75
