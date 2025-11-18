"""
Unit tests for Speech-to-Text (STT) providers
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
import asyncio

from src.voice_engine.stt import (
    TranscriptionResult,
    STTProvider,
    DeepgramSTT,
    MockSTT,
    create_stt_provider,
)


class TestTranscriptionResult:
    """Test TranscriptionResult dataclass"""

    def test_transcription_result_creation(self):
        """Test creating a TranscriptionResult"""
        result = TranscriptionResult(
            text="Hello world",
            confidence=0.95,
            words=[{"word": "Hello", "confidence": 0.96}],
            is_final=True,
            language="en",
            duration=2.5,
        )

        assert result.text == "Hello world"
        assert result.confidence == 0.95
        assert len(result.words) == 1
        assert result.is_final is True
        assert result.language == "en"
        assert result.duration == 2.5

    def test_transcription_result_defaults(self):
        """Test TranscriptionResult with default values"""
        result = TranscriptionResult(
            text="Test", confidence=0.9, words=[]
        )

        assert result.is_final is True
        assert result.language is None
        assert result.duration is None


class TestMockSTT:
    """Test MockSTT provider"""

    @pytest.mark.asyncio
    async def test_mock_transcribe_stream(self):
        """Test mock streaming transcription"""
        stt = MockSTT()

        # Create mock audio stream
        async def audio_generator():
            yield b"audio_chunk_1"
            yield b"audio_chunk_2"

        # Transcribe stream
        results = []
        async for result in stt.transcribe_stream(audio_generator()):
            results.append(result)

        assert len(results) == 2
        assert all(isinstance(r, TranscriptionResult) for r in results)
        assert all(r.text == "This is a mock transcription" for r in results)
        assert all(r.confidence == 0.95 for r in results)
        assert all(r.is_final for r in results)

    @pytest.mark.asyncio
    async def test_mock_transcribe_file(self):
        """Test mock file transcription"""
        stt = MockSTT()

        result = await stt.transcribe_file("/fake/path/audio.wav")

        assert isinstance(result, TranscriptionResult)
        assert result.text == "This is a mock transcription of the audio file"
        assert result.confidence == 0.95
        assert result.is_final is True
        assert result.duration == 10.0


class TestDeepgramSTT:
    """Test DeepgramSTT provider"""

    def test_deepgram_initialization(self):
        """Test Deepgram STT initialization"""
        with patch("src.voice_engine.stt.DeepgramClient") as mock_deepgram:
            stt = DeepgramSTT(api_key="test_api_key", model="nova-2")

            assert stt.api_key == "test_api_key"
            assert stt.model == "nova-2"
            mock_deepgram.assert_called_once_with("test_api_key")

    def test_deepgram_default_model(self):
        """Test Deepgram with default model"""
        with patch("src.voice_engine.stt.DeepgramClient"):
            stt = DeepgramSTT(api_key="test_api_key")
            assert stt.model == "nova-2"

    @pytest.mark.asyncio
    async def test_deepgram_transcribe_file(self):
        """Test Deepgram file transcription"""
        mock_response = {
            "results": {
                "channels": [
                    {
                        "alternatives": [
                            {
                                "transcript": "Hello world",
                                "confidence": 0.98,
                                "words": [
                                    {"word": "Hello", "confidence": 0.99},
                                    {"word": "world", "confidence": 0.97},
                                ],
                            }
                        ]
                    }
                ]
            },
            "metadata": {"duration": 5.2},
        }

        with patch("src.voice_engine.stt.DeepgramClient") as mock_deepgram_class:
            # Setup mock
            mock_client = MagicMock()
            mock_deepgram_class.return_value = mock_client
            mock_client.transcription.prerecorded = AsyncMock(return_value=mock_response)

            # Mock file read
            with patch("builtins.open", mock_open(read_data=b"fake_audio_data")):
                stt = DeepgramSTT(api_key="test_key")
                result = await stt.transcribe_file("/fake/path/audio.wav")

                assert isinstance(result, TranscriptionResult)
                assert result.text == "Hello world"
                assert result.confidence == 0.98
                assert len(result.words) == 2
                assert result.is_final is True
                assert result.duration == 5.2

    @pytest.mark.asyncio
    async def test_deepgram_transcribe_file_error(self):
        """Test Deepgram file transcription error handling"""
        with patch("src.voice_engine.stt.DeepgramClient") as mock_deepgram_class:
            mock_client = MagicMock()
            mock_deepgram_class.return_value = mock_client
            mock_client.transcription.prerecorded = AsyncMock(
                side_effect=Exception("API Error")
            )

            with patch("builtins.open", mock_open(read_data=b"fake_audio")):
                stt = DeepgramSTT(api_key="test_key")

                with pytest.raises(Exception, match="API Error"):
                    await stt.transcribe_file("/fake/path/audio.wav")

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_deepgram_transcribe_stream(self):
        """Test Deepgram streaming transcription"""
        # This is a complex integration test - simplified for unit testing
        with patch("src.voice_engine.stt.DeepgramClient") as mock_deepgram_class:
            # Setup complex mock for streaming
            mock_client = MagicMock()
            mock_deepgram_class.return_value = mock_client

            mock_connection = MagicMock()
            mock_connection.event = MagicMock()
            mock_connection.event.TRANSCRIPT_RECEIVED = "transcript_received"
            mock_connection.registerHandler = MagicMock()
            mock_connection.send = AsyncMock()
            mock_connection.finish = AsyncMock()

            mock_client.transcription.live = AsyncMock(return_value=mock_connection)

            stt = DeepgramSTT(api_key="test_key")

            # Create simple audio stream
            async def audio_generator():
                yield b"chunk1"

            # Note: Full streaming test would require more complex mocking
            # This tests basic setup
            try:
                results = []
                async for result in stt.transcribe_stream(audio_generator()):
                    results.append(result)
                    break  # Exit early for test
            except (asyncio.TimeoutError, StopAsyncIteration):
                pass  # Expected for mock

            # Verify connection was set up
            mock_client.transcription.live.assert_called_once()


class TestSTTFactory:
    """Test STT provider factory function"""

    def test_create_mock_stt(self):
        """Test creating mock STT provider"""
        stt = create_stt_provider(provider="mock")
        assert isinstance(stt, MockSTT)

    def test_create_deepgram_stt(self):
        """Test creating Deepgram STT provider"""
        with patch("src.voice_engine.stt.DeepgramClient"):
            stt = create_stt_provider(
                provider="deepgram", api_key="test_key", model="nova-2"
            )
            assert isinstance(stt, DeepgramSTT)
            assert stt.api_key == "test_key"
            assert stt.model == "nova-2"

    def test_create_deepgram_without_api_key(self):
        """Test creating Deepgram without API key raises error"""
        with pytest.raises(ValueError, match="API key required"):
            create_stt_provider(provider="deepgram")

    def test_create_unknown_provider(self):
        """Test creating unknown provider raises error"""
        with pytest.raises(ValueError, match="Unknown STT provider"):
            create_stt_provider(provider="unknown_provider")

    def test_create_deepgram_with_kwargs(self):
        """Test creating Deepgram with additional kwargs"""
        with patch("src.voice_engine.stt.DeepgramClient"):
            stt = create_stt_provider(
                provider="deepgram",
                api_key="test_key",
                model="enhanced",
            )
            assert stt.model == "enhanced"


@pytest.mark.integration
class TestSTTIntegration:
    """Integration tests for STT (require API keys)"""

    @pytest.mark.requires_api_keys
    @pytest.mark.asyncio
    async def test_real_deepgram_transcription(self):
        """
        Test with real Deepgram API (requires DEEPGRAM_API_KEY env var)
        This test is skipped in CI
        """
        import os

        api_key = os.getenv("DEEPGRAM_API_KEY")
        if not api_key:
            pytest.skip("DEEPGRAM_API_KEY not set")

        # This would test with a real audio file
        # stt = DeepgramSTT(api_key=api_key)
        # result = await stt.transcribe_file("path/to/test/audio.wav")
        # assert result.text
        # assert result.confidence > 0

        pytest.skip("Integration test - implement with real audio file")
