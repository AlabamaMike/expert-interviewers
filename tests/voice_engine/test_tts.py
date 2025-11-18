"""
Unit tests for Text-to-Speech (TTS) providers
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.voice_engine.tts import (
    AudioResult,
    TTSProvider,
    ElevenLabsTTS,
    MockTTS,
    create_tts_provider,
)


class TestAudioResult:
    """Test AudioResult dataclass"""

    def test_audio_result_creation(self):
        """Test creating an AudioResult"""
        audio_data = b"fake_audio_bytes"
        result = AudioResult(
            audio_data=audio_data,
            format="mp3",
            sample_rate=44100,
            duration=5.5,
        )

        assert result.audio_data == audio_data
        assert result.format == "mp3"
        assert result.sample_rate == 44100
        assert result.duration == 5.5

    def test_audio_result_defaults(self):
        """Test AudioResult with default values"""
        result = AudioResult(audio_data=b"test")

        assert result.format == "mp3"
        assert result.sample_rate == 44100
        assert result.duration is None


class TestMockTTS:
    """Test MockTTS provider"""

    @pytest.mark.asyncio
    async def test_mock_synthesize(self):
        """Test mock speech synthesis"""
        tts = MockTTS()
        text = "Hello world"

        result = await tts.synthesize(text)

        assert isinstance(result, AudioResult)
        assert text.encode() in result.audio_data
        assert result.format == "mp3"
        assert result.sample_rate == 44100
        assert result.duration is not None
        assert result.duration == len(text) * 0.1

    @pytest.mark.asyncio
    async def test_mock_synthesize_with_settings(self):
        """Test mock synthesis with voice settings"""
        tts = MockTTS()
        settings = {"stability": 0.8, "similarity_boost": 0.9}

        result = await tts.synthesize("Test", voice_settings=settings)

        assert isinstance(result, AudioResult)
        assert result.audio_data

    @pytest.mark.asyncio
    async def test_mock_synthesize_streaming(self):
        """Test mock streaming synthesis"""
        tts = MockTTS()
        text = "Test streaming synthesis"

        chunks = []
        async for chunk in tts.synthesize_streaming(text):
            chunks.append(chunk)

        assert len(chunks) > 0
        # Verify chunks combine to original audio
        full_audio = b"".join(chunks)
        assert text.encode() in full_audio

    @pytest.mark.asyncio
    async def test_mock_streaming_chunk_size(self):
        """Test mock streaming produces appropriate chunk sizes"""
        tts = MockTTS()
        text = "A" * 5000  # Long text

        chunks = []
        async for chunk in tts.synthesize_streaming(text):
            chunks.append(chunk)
            assert len(chunk) <= 1024

        assert len(chunks) > 1


class TestElevenLabsTTS:
    """Test ElevenLabsTTS provider"""

    def test_elevenlabs_initialization(self):
        """Test ElevenLabs TTS initialization"""
        tts = ElevenLabsTTS(
            api_key="test_key",
            voice_id="test_voice",
            model="eleven_monolingual_v1",
        )

        assert tts.api_key == "test_key"
        assert tts.voice_id == "test_voice"
        assert tts.model == "eleven_monolingual_v1"

    def test_elevenlabs_default_model(self):
        """Test ElevenLabs with default model"""
        tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")
        assert tts.model == "eleven_monolingual_v1"

    @pytest.mark.asyncio
    async def test_elevenlabs_synthesize(self):
        """Test ElevenLabs speech synthesis"""
        mock_audio = b"fake_elevenlabs_audio_data"

        with patch("src.voice_engine.tts.generate", return_value=mock_audio):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")
            result = await tts.synthesize("Hello world")

            assert isinstance(result, AudioResult)
            assert result.audio_data == mock_audio
            assert result.format == "mp3"
            assert result.sample_rate == 44100

    @pytest.mark.asyncio
    async def test_elevenlabs_synthesize_with_settings(self):
        """Test ElevenLabs synthesis with custom voice settings"""
        mock_audio = b"audio_data"

        with patch("src.voice_engine.tts.generate", return_value=mock_audio) as mock_gen:
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")

            voice_settings = {"stability": 0.7, "similarity_boost": 0.8}
            result = await tts.synthesize("Test", voice_settings=voice_settings)

            assert result.audio_data == mock_audio
            # Verify generate was called with correct parameters
            mock_gen.assert_called_once()
            call_kwargs = mock_gen.call_args.kwargs
            assert call_kwargs["text"] == "Test"
            assert call_kwargs["api_key"] == "test_key"

    @pytest.mark.asyncio
    async def test_elevenlabs_synthesize_default_settings(self):
        """Test ElevenLabs synthesis with default voice settings"""
        mock_audio = b"audio_data"

        with patch("src.voice_engine.tts.generate", return_value=mock_audio):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")
            result = await tts.synthesize("Test without settings")

            assert result.audio_data == mock_audio

    @pytest.mark.asyncio
    async def test_elevenlabs_synthesize_error(self):
        """Test ElevenLabs synthesis error handling"""
        with patch("src.voice_engine.tts.generate", side_effect=Exception("API Error")):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")

            with pytest.raises(Exception, match="API Error"):
                await tts.synthesize("This will fail")

    @pytest.mark.asyncio
    async def test_elevenlabs_synthesize_streaming(self):
        """Test ElevenLabs streaming synthesis"""
        mock_audio = b"A" * 10000  # 10KB of audio data

        with patch("src.voice_engine.tts.generate", return_value=mock_audio):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")

            chunks = []
            async for chunk in tts.synthesize_streaming("Test streaming"):
                chunks.append(chunk)

            # Verify chunks were produced
            assert len(chunks) > 0
            # Verify chunks combine to original
            combined = b"".join(chunks)
            assert combined == mock_audio

    @pytest.mark.asyncio
    async def test_elevenlabs_streaming_chunk_sizes(self):
        """Test ElevenLabs streaming produces appropriate chunk sizes"""
        mock_audio = b"X" * 20000  # 20KB

        with patch("src.voice_engine.tts.generate", return_value=mock_audio):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")

            chunks = []
            async for chunk in tts.synthesize_streaming("Long text"):
                chunks.append(chunk)
                # Each chunk should be at most chunk_size (4096 bytes)
                assert len(chunk) <= 4096

            # Should have multiple chunks
            assert len(chunks) > 1

    @pytest.mark.asyncio
    async def test_elevenlabs_streaming_error(self):
        """Test ElevenLabs streaming error handling"""
        with patch("src.voice_engine.tts.generate", side_effect=Exception("Stream Error")):
            tts = ElevenLabsTTS(api_key="test_key", voice_id="test_voice")

            with pytest.raises(Exception, match="Stream Error"):
                async for _ in tts.synthesize_streaming("This will fail"):
                    pass


class TestTTSFactory:
    """Test TTS provider factory function"""

    def test_create_mock_tts(self):
        """Test creating mock TTS provider"""
        tts = create_tts_provider(provider="mock")
        assert isinstance(tts, MockTTS)

    def test_create_elevenlabs_tts(self):
        """Test creating ElevenLabs TTS provider"""
        tts = create_tts_provider(
            provider="elevenlabs",
            api_key="test_key",
            voice_id="test_voice",
            model="eleven_multilingual_v1",
        )
        assert isinstance(tts, ElevenLabsTTS)
        assert tts.api_key == "test_key"
        assert tts.voice_id == "test_voice"
        assert tts.model == "eleven_multilingual_v1"

    def test_create_elevenlabs_without_api_key(self):
        """Test creating ElevenLabs without API key raises error"""
        with pytest.raises(ValueError, match="API key and voice_id required"):
            create_tts_provider(provider="elevenlabs")

    def test_create_elevenlabs_without_voice_id(self):
        """Test creating ElevenLabs without voice_id raises error"""
        with pytest.raises(ValueError, match="API key and voice_id required"):
            create_tts_provider(provider="elevenlabs", api_key="test_key")

    def test_create_unknown_provider(self):
        """Test creating unknown provider raises error"""
        with pytest.raises(ValueError, match="Unknown TTS provider"):
            create_tts_provider(provider="unknown_provider")

    def test_create_elevenlabs_default_model(self):
        """Test creating ElevenLabs with default model"""
        tts = create_tts_provider(
            provider="elevenlabs", api_key="test_key", voice_id="test_voice"
        )
        assert tts.model == "eleven_monolingual_v1"


@pytest.mark.integration
class TestTTSIntegration:
    """Integration tests for TTS (require API keys)"""

    @pytest.mark.requires_api_keys
    @pytest.mark.asyncio
    async def test_real_elevenlabs_synthesis(self):
        """
        Test with real ElevenLabs API (requires ELEVENLABS_API_KEY env var)
        This test is skipped in CI
        """
        import os

        api_key = os.getenv("ELEVENLABS_API_KEY")
        voice_id = os.getenv("ELEVENLABS_VOICE_ID")

        if not api_key or not voice_id:
            pytest.skip("ELEVENLABS_API_KEY or ELEVENLABS_VOICE_ID not set")

        # This would test with real API
        # tts = ElevenLabsTTS(api_key=api_key, voice_id=voice_id)
        # result = await tts.synthesize("Hello world")
        # assert len(result.audio_data) > 0
        # assert result.format == "mp3"

        pytest.skip("Integration test - implement with real API")


class TestTTSProviderInterface:
    """Test that all TTS providers implement the interface correctly"""

    @pytest.mark.asyncio
    async def test_mock_tts_implements_interface(self):
        """Verify MockTTS implements TTSProvider interface"""
        tts = MockTTS()
        assert isinstance(tts, TTSProvider)

        # Test required methods exist and work
        result = await tts.synthesize("test")
        assert isinstance(result, AudioResult)

        # Test streaming method exists
        chunk_count = 0
        async for _ in tts.synthesize_streaming("test"):
            chunk_count += 1
        assert chunk_count > 0

    @pytest.mark.asyncio
    async def test_elevenlabs_implements_interface(self):
        """Verify ElevenLabsTTS implements TTSProvider interface"""
        with patch("src.voice_engine.tts.generate", return_value=b"audio"):
            tts = ElevenLabsTTS(api_key="key", voice_id="voice")
            assert isinstance(tts, TTSProvider)

            # Test required methods exist and work
            result = await tts.synthesize("test")
            assert isinstance(result, AudioResult)

            # Test streaming method exists
            chunk_count = 0
            async for _ in tts.synthesize_streaming("test"):
                chunk_count += 1
            assert chunk_count > 0
