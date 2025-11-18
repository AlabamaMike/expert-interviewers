"""
Unit tests for Response Analyzer
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from uuid import uuid4

from src.intelligence.response_analyzer import ResponseAnalyzer, ResponseAnalysis
from src.models.interview import ResponseSentiment, InterviewResponse


class TestResponseAnalysis:
    """Test ResponseAnalysis dataclass"""

    def test_response_analysis_creation(self):
        """Test creating a ResponseAnalysis"""
        analysis = ResponseAnalysis(
            sentiment=ResponseSentiment.POSITIVE,
            confidence=0.85,
            key_phrases=["great product", "easy to use"],
            themes=["usability", "satisfaction"],
            information_density=0.75,
            requires_clarification=False,
            signals=["enthusiasm"],
            contradictions=[],
            notable_content="User expresses strong satisfaction",
        )

        assert analysis.sentiment == ResponseSentiment.POSITIVE
        assert analysis.confidence == 0.85
        assert len(analysis.key_phrases) == 2
        assert len(analysis.themes) == 2
        assert analysis.information_density == 0.75
        assert not analysis.requires_clarification


class TestResponseAnalyzer:
    """Test ResponseAnalyzer class"""

    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM provider"""
        llm = AsyncMock()
        return llm

    @pytest.fixture
    def analyzer(self, mock_llm):
        """Create ResponseAnalyzer with mock LLM"""
        return ResponseAnalyzer(mock_llm)

    @pytest.mark.asyncio
    async def test_analyze_response_success(self, analyzer, mock_llm):
        """Test successful response analysis"""
        # Mock LLM structured response
        mock_llm.generate_structured.return_value = {
            "sentiment": "positive",
            "confidence": 0.9,
            "key_phrases": ["love it", "highly recommend"],
            "themes": ["satisfaction", "recommendation"],
            "information_density": 0.8,
            "requires_clarification": False,
            "signals": ["enthusiasm", "confidence"],
            "contradictions": [],
            "notable_content": "Strong positive feedback with recommendation",
        }

        result = await analyzer.analyze_response(
            question="How do you feel about our product?",
            response="I absolutely love it! Would highly recommend to others.",
        )

        assert isinstance(result, ResponseAnalysis)
        assert result.sentiment == ResponseSentiment.POSITIVE
        assert result.confidence == 0.9
        assert len(result.key_phrases) == 2
        assert len(result.themes) == 2
        assert result.information_density == 0.8
        assert not result.requires_clarification
        assert "enthusiasm" in result.signals
        mock_llm.generate_structured.assert_called_once()

    @pytest.mark.asyncio
    async def test_analyze_response_with_context(self, analyzer, mock_llm):
        """Test response analysis with additional context"""
        mock_llm.generate_structured.return_value = {
            "sentiment": "neutral",
            "confidence": 0.7,
            "information_density": 0.5,
        }

        context = {
            "previous_responses": "User mentioned budget constraints earlier",
            "research_objective": "Understand pricing concerns",
        }

        result = await analyzer.analyze_response(
            question="Would you purchase at this price?",
            response="Maybe, I need to think about it.",
            context=context,
        )

        assert isinstance(result, ResponseAnalysis)
        # Verify context was included in the prompt
        call_args = mock_llm.generate_structured.call_args
        prompt = call_args.kwargs["prompt"]
        assert "budget constraints" in prompt
        assert "pricing concerns" in prompt

    @pytest.mark.asyncio
    async def test_analyze_response_requires_clarification(self, analyzer, mock_llm):
        """Test analysis identifying response that needs clarification"""
        mock_llm.generate_structured.return_value = {
            "sentiment": "neutral",
            "confidence": 0.5,
            "key_phrases": ["okay", "fine"],
            "themes": ["ambiguous"],
            "information_density": 0.2,
            "requires_clarification": True,
            "signals": ["vague", "hesitation"],
            "contradictions": [],
            "notable_content": "Response is vague and lacks detail",
        }

        result = await analyzer.analyze_response(
            question="What do you think about the new feature?",
            response="It's okay, I guess.",
        )

        assert result.requires_clarification
        assert result.information_density < 0.5
        assert "vague" in result.signals

    @pytest.mark.asyncio
    async def test_analyze_response_with_contradictions(self, analyzer, mock_llm):
        """Test analysis detecting contradictions"""
        mock_llm.generate_structured.return_value = {
            "sentiment": "neutral",
            "confidence": 0.6,
            "information_density": 0.6,
            "contradictions": [
                "Says satisfied but mentions multiple problems",
                "Claims to use daily but doesn't know basic features",
            ],
        }

        result = await analyzer.analyze_response(
            question="How often do you use the app?",
            response="I use it every day, but I'm not sure how most features work.",
        )

        assert len(result.contradictions) == 2
        assert result.confidence < 0.7

    @pytest.mark.asyncio
    async def test_analyze_response_error_handling(self, analyzer, mock_llm):
        """Test response analysis error handling"""
        # Simulate LLM error
        mock_llm.generate_structured.side_effect = Exception("LLM API Error")

        result = await analyzer.analyze_response(
            question="Test question", response="Test response"
        )

        # Should return default analysis on error
        assert isinstance(result, ResponseAnalysis)
        assert result.sentiment == ResponseSentiment.NEUTRAL
        assert result.confidence == 0.0
        assert result.information_density == 0.5
        assert result.notable_content == "Analysis failed"

    @pytest.mark.asyncio
    async def test_analyze_response_validates_schema(self, analyzer, mock_llm):
        """Test that correct schema is passed to LLM"""
        mock_llm.generate_structured.return_value = {
            "sentiment": "positive",
            "confidence": 0.8,
            "information_density": 0.7,
        }

        await analyzer.analyze_response(
            question="Test", response="Test response"
        )

        # Verify schema was passed
        call_args = mock_llm.generate_structured.call_args
        schema = call_args.kwargs["output_schema"]

        assert schema["type"] == "object"
        assert "sentiment" in schema["properties"]
        assert "confidence" in schema["properties"]
        assert "information_density" in schema["properties"]
        assert schema["properties"]["sentiment"]["enum"] == [
            "very_positive",
            "positive",
            "neutral",
            "negative",
            "very_negative",
        ]

    @pytest.mark.asyncio
    async def test_analyze_response_different_sentiments(self, analyzer, mock_llm):
        """Test analysis with different sentiment values"""
        sentiments = [
            "very_positive",
            "positive",
            "neutral",
            "negative",
            "very_negative",
        ]

        for sentiment in sentiments:
            mock_llm.generate_structured.return_value = {
                "sentiment": sentiment,
                "confidence": 0.8,
                "information_density": 0.6,
            }

            result = await analyzer.analyze_response(
                question="Test", response="Test"
            )

            assert result.sentiment == ResponseSentiment(sentiment)

    @pytest.mark.asyncio
    async def test_compare_responses_success(self, analyzer, mock_llm):
        """Test comparing multiple responses"""
        # Create mock responses
        responses = [
            InterviewResponse(
                response_id=str(uuid4()),
                interview_id=str(uuid4()),
                question_id=str(uuid4()),
                section_name="Product Feedback",
                question_text="How satisfied are you?",
                response_text="Very satisfied",
                response_audio_url="",
                transcription_confidence=0.95,
                response_duration=3.0,
                timestamp=datetime.utcnow(),
                sentiment="positive",
                sentiment_confidence=0.9,
                quality_score=0.8,
                follow_up_actions=[],
                metadata={},
            ),
            InterviewResponse(
                response_id=str(uuid4()),
                interview_id=str(uuid4()),
                question_id=str(uuid4()),
                section_name="Product Feedback",
                question_text="Would you recommend?",
                response_text="Definitely!",
                response_audio_url="",
                transcription_confidence=0.95,
                response_duration=2.0,
                timestamp=datetime.utcnow(),
                sentiment="positive",
                sentiment_confidence=0.95,
                quality_score=0.9,
                follow_up_actions=[],
                metadata={},
            ),
        ]

        # Mock LLM response
        mock_response = MagicMock()
        mock_response.content = "Pattern: User shows consistent positive sentiment..."
        mock_llm.generate.return_value = mock_response

        result = await analyzer.compare_responses(
            responses=responses,
            research_objective="Understand user satisfaction",
        )

        assert isinstance(result, dict)
        assert "analysis" in result
        assert result["response_count"] == 2
        assert result["research_objective"] == "Understand user satisfaction"
        mock_llm.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_compare_responses_builds_correct_prompt(self, analyzer, mock_llm):
        """Test that comparison builds correct prompt"""
        responses = [
            InterviewResponse(
                response_id=str(uuid4()),
                interview_id=str(uuid4()),
                question_id=str(uuid4()),
                section_name="Section 1",
                question_text="Q1?",
                response_text="A1",
                response_audio_url="",
                transcription_confidence=0.95,
                response_duration=2.0,
                timestamp=datetime.utcnow(),
                sentiment="neutral",
                sentiment_confidence=0.8,
                quality_score=0.7,
                follow_up_actions=[],
                metadata={},
            )
        ]

        mock_response = MagicMock()
        mock_response.content = "Analysis..."
        mock_llm.generate.return_value = mock_response

        await analyzer.compare_responses(
            responses=responses,
            research_objective="Test objective",
        )

        call_args = mock_llm.generate.call_args
        prompt = call_args.kwargs["prompt"]

        assert "Test objective" in prompt
        assert "Q1?" in prompt
        assert "A1" in prompt

    @pytest.mark.asyncio
    async def test_compare_responses_error_handling(self, analyzer, mock_llm):
        """Test comparison error handling"""
        mock_llm.generate.side_effect = Exception("Comparison error")

        result = await analyzer.compare_responses(
            responses=[], research_objective="Test"
        )

        assert "error" in result
        assert result["error"] == "Comparison error"

    def test_build_analysis_prompt_basic(self, analyzer):
        """Test building basic analysis prompt"""
        prompt = analyzer._build_analysis_prompt(
            question="What do you think?",
            response="I like it.",
            context=None,
        )

        assert "What do you think?" in prompt
        assert "I like it." in prompt
        assert "Sentiment" in prompt
        assert "Information Density" in prompt

    def test_build_analysis_prompt_with_context(self, analyzer):
        """Test building prompt with context"""
        context = {
            "previous_responses": "User mentioned concerns about price",
            "research_objective": "Understand value perception",
        }

        prompt = analyzer._build_analysis_prompt(
            question="Is it worth the price?",
            response="Yes, definitely.",
            context=context,
        )

        assert "concerns about price" in prompt
        assert "value perception" in prompt
        assert "Is it worth the price?" in prompt
