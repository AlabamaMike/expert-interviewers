"""
Integration tests for complete interview flow
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from uuid import uuid4

from src.models.call_guide import CallGuide, CallGuideSection, Question
from src.models.interview import Interview, InterviewStatus
from src.intelligence.llm_provider import MockLLMProvider
from src.voice_engine.stt import MockSTT
from src.voice_engine.tts import MockTTS


@pytest.mark.integration
class TestInterviewFlow:
    """Integration tests for end-to-end interview flow"""

    @pytest.fixture
    def sample_call_guide(self):
        """Create a sample call guide"""
        questions = [
            Question(
                question_id=str(uuid4()),
                text="How satisfied are you with our product?",
                required=True,
            ),
            Question(
                question_id=str(uuid4()),
                text="What features do you use most?",
                required=True,
            ),
        ]

        section = CallGuideSection(
            section_id=str(uuid4()),
            name="Product Feedback",
            description="Gather product feedback",
            questions=questions,
            order=1,
        )

        return CallGuide(
            call_guide_id=str(uuid4()),
            name="Product Feedback Interview",
            version="1.0",
            research_objective="Understand user satisfaction",
            sections=[section],
            opening_script="Hello, thank you for your time.",
            closing_script="Thank you for your feedback.",
            consent_script="Do you consent to this interview?",
            estimated_duration=15,
        )

    @pytest.fixture
    def sample_interview(self, sample_call_guide):
        """Create a sample interview"""
        return Interview(
            interview_id=str(uuid4()),
            call_guide_id=sample_call_guide.call_guide_id,
            call_guide_version=sample_call_guide.version,
            respondent_id=str(uuid4()),
            respondent_name="Test User",
            respondent_email="test@example.com",
            status=InterviewStatus.SCHEDULED,
            scheduled_at=datetime.utcnow(),
            responses=[],
            metadata={},
        )

    @pytest.mark.asyncio
    async def test_mock_interview_components(
        self, sample_call_guide, sample_interview
    ):
        """Test that all mock components work together"""
        # Initialize mock components
        stt = MockSTT()
        tts = MockTTS()
        llm = MockLLMProvider()

        # Test STT
        audio_result = await stt.transcribe_file("fake_path.wav")
        assert audio_result.text
        assert audio_result.confidence > 0

        # Test TTS
        speech_result = await tts.synthesize("Test question")
        assert speech_result.audio_data

        # Test LLM
        llm_response = await llm.generate("Analyze this response")
        assert llm_response.content

        # Verify call guide structure
        assert len(sample_call_guide.sections) == 1
        assert len(sample_call_guide.sections[0].questions) == 2

        # Verify interview setup
        assert sample_interview.status == InterviewStatus.SCHEDULED
        assert sample_interview.call_guide_id == sample_call_guide.call_guide_id

    @pytest.mark.asyncio
    async def test_interview_state_transitions(self, sample_interview):
        """Test interview status transitions"""
        # Initial state
        assert sample_interview.status == InterviewStatus.SCHEDULED

        # Start interview
        sample_interview.status = InterviewStatus.IN_PROGRESS
        sample_interview.started_at = datetime.utcnow()
        assert sample_interview.status == InterviewStatus.IN_PROGRESS
        assert sample_interview.started_at is not None

        # Complete interview
        sample_interview.status = InterviewStatus.COMPLETED
        sample_interview.completed_at = datetime.utcnow()
        assert sample_interview.status == InterviewStatus.COMPLETED
        assert sample_interview.completed_at is not None

    @pytest.mark.asyncio
    async def test_response_collection_flow(self, sample_call_guide, sample_interview):
        """Test collecting responses during interview"""
        from src.models.interview import InterviewResponse, ResponseSentiment

        # Simulate answering first question
        question = sample_call_guide.sections[0].questions[0]

        response1 = InterviewResponse(
            interview_id=sample_interview.interview_id,
            question_id=question.question_id,
            section_name=sample_call_guide.sections[0].name,
            question_text=question.text,
            response_text="I'm very satisfied with the product.",
            sentiment=ResponseSentiment.POSITIVE,
            confidence_score=0.9,
        )

        sample_interview.responses.append(response1)

        # Verify response was added
        assert len(sample_interview.responses) == 1
        assert sample_interview.responses[0].sentiment == ResponseSentiment.POSITIVE

    @pytest.mark.asyncio
    async def test_follow_up_generation_flow(self, sample_interview):
        """Test follow-up question generation flow"""
        from src.models.interview import InterviewResponse

        # Create initial vague response
        initial_response = InterviewResponse(
            interview_id=sample_interview.interview_id,
            question_id=str(uuid4()),
            section_name="Test",
            question_text="What do you think?",
            response_text="It's okay.",
            information_density=0.2,
            requires_clarification=True,
        )

        # Simulate follow-up generation
        follow_up_question = "Can you elaborate on that?"
        initial_response.generated_follow_ups.append(follow_up_question)

        # Create follow-up response
        follow_up_response = InterviewResponse(
            interview_id=sample_interview.interview_id,
            question_id=str(uuid4()),
            section_name="Test",
            question_text=follow_up_question,
            response_text="Well, I like the features but the UI could be better.",
            is_follow_up=True,
            parent_response_id=initial_response.response_id,
            information_density=0.7,
        )

        sample_interview.responses.extend([initial_response, follow_up_response])

        # Verify follow-up flow
        assert len(initial_response.generated_follow_ups) == 1
        assert follow_up_response.is_follow_up
        assert follow_up_response.parent_response_id == initial_response.response_id
        assert follow_up_response.information_density > initial_response.information_density


@pytest.mark.integration
class TestComponentIntegration:
    """Test integration between different system components"""

    @pytest.mark.asyncio
    async def test_stt_to_llm_pipeline(self):
        """Test STT output feeding into LLM analysis"""
        stt = MockSTT()
        llm = MockLLMProvider()

        # Transcribe audio
        transcription = await stt.transcribe_file("fake_audio.wav")

        # Analyze transcribed text with LLM
        analysis = await llm.generate(
            prompt=f"Analyze this response: {transcription.text}",
            system_prompt="You are a research analyst.",
        )

        assert transcription.text in analysis.content
        assert analysis.tokens_used > 0

    @pytest.mark.asyncio
    async def test_llm_to_tts_pipeline(self):
        """Test LLM output feeding into TTS"""
        llm = MockLLMProvider()
        tts = MockTTS()

        # Generate follow-up question with LLM
        llm_response = await llm.generate(
            prompt="Generate a follow-up question about user satisfaction"
        )

        # Convert to speech
        speech = await tts.synthesize(llm_response.content)

        assert speech.audio_data
        assert len(speech.audio_data) > 0

    @pytest.mark.asyncio
    async def test_full_question_answer_cycle(self):
        """Test complete question-answer-analysis cycle"""
        llm = MockLLMProvider()
        tts = MockTTS()
        stt = MockSTT()

        # 1. Generate question
        question_response = await llm.generate("Generate an interview question")
        question_text = question_response.content

        # 2. Convert to speech
        question_audio = await tts.synthesize(question_text)
        assert question_audio.audio_data

        # 3. Simulate respondent answer (STT transcription)
        async def mock_audio_stream():
            yield b"audio_chunk"

        async for transcription in stt.transcribe_stream(mock_audio_stream()):
            answer_text = transcription.text

            # 4. Analyze answer
            analysis = await llm.generate_structured(
                prompt=f"Analyze this interview response: {answer_text}",
                output_schema={
                    "type": "object",
                    "properties": {
                        "sentiment": {"type": "string"},
                        "quality": {"type": "number"},
                    },
                },
            )

            assert "sentiment" in analysis or "mock" in analysis
            break  # Just test one cycle


@pytest.mark.integration
@pytest.mark.slow
class TestPerformanceIntegration:
    """Performance-related integration tests"""

    @pytest.mark.asyncio
    async def test_concurrent_mock_stt_calls(self):
        """Test multiple concurrent STT transcriptions"""
        import asyncio

        stt = MockSTT()

        # Create multiple transcription tasks
        tasks = [
            stt.transcribe_file(f"audio_{i}.wav")
            for i in range(10)
        ]

        # Run concurrently
        results = await asyncio.gather(*tasks)

        # Verify all succeeded
        assert len(results) == 10
        assert all(r.text for r in results)
        assert all(r.confidence > 0 for r in results)

    @pytest.mark.asyncio
    async def test_concurrent_mock_tts_calls(self):
        """Test multiple concurrent TTS synthesis"""
        import asyncio

        tts = MockTTS()

        # Create multiple synthesis tasks
        texts = [f"Test question {i}" for i in range(10)]
        tasks = [tts.synthesize(text) for text in texts]

        # Run concurrently
        results = await asyncio.gather(*tasks)

        # Verify all succeeded
        assert len(results) == 10
        assert all(r.audio_data for r in results)

    @pytest.mark.asyncio
    async def test_concurrent_mock_llm_calls(self):
        """Test multiple concurrent LLM generations"""
        import asyncio

        llm = MockLLMProvider()

        # Create multiple generation tasks
        tasks = [
            llm.generate(f"Prompt {i}")
            for i in range(10)
        ]

        # Run concurrently
        results = await asyncio.gather(*tasks)

        # Verify all succeeded
        assert len(results) == 10
        assert all(r.content for r in results)
