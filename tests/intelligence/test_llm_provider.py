"""
Unit tests for LLM providers
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json

from src.intelligence.llm_provider import (
    LLMResponse,
    LLMProvider,
    ClaudeProvider,
    MockLLMProvider,
    create_llm_provider,
)


class TestLLMResponse:
    """Test LLMResponse dataclass"""

    def test_llm_response_creation(self):
        """Test creating an LLMResponse"""
        response = LLMResponse(
            content="Test response",
            model="claude-3-sonnet",
            tokens_used=150,
            finish_reason="stop",
            metadata={"input_tokens": 50, "output_tokens": 100},
        )

        assert response.content == "Test response"
        assert response.model == "claude-3-sonnet"
        assert response.tokens_used == 150
        assert response.finish_reason == "stop"
        assert response.metadata["input_tokens"] == 50


class TestMockLLMProvider:
    """Test MockLLMProvider"""

    @pytest.mark.asyncio
    async def test_mock_generate(self):
        """Test mock LLM generation"""
        llm = MockLLMProvider()
        prompt = "What is the capital of France?"

        response = await llm.generate(prompt)

        assert isinstance(response, LLMResponse)
        assert "mock" in response.content.lower()
        assert prompt[:50] in response.content
        assert response.model == "mock-model"
        assert response.tokens_used > 0
        assert response.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_mock_generate_with_parameters(self):
        """Test mock generation with various parameters"""
        llm = MockLLMProvider()

        response = await llm.generate(
            prompt="Test prompt",
            system_prompt="You are a helpful assistant",
            temperature=0.5,
            max_tokens=500,
        )

        assert isinstance(response, LLMResponse)
        assert response.content

    @pytest.mark.asyncio
    async def test_mock_generate_structured(self):
        """Test mock structured generation"""
        llm = MockLLMProvider()
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}, "age": {"type": "number"}},
        }

        response = await llm.generate_structured(
            prompt="Generate a person", output_schema=schema
        )

        assert isinstance(response, dict)
        assert "mock" in response
        assert "prompt" in response

    @pytest.mark.asyncio
    async def test_mock_generate_structured_with_system_prompt(self):
        """Test mock structured generation with system prompt"""
        llm = MockLLMProvider()
        schema = {"type": "object", "properties": {}}

        response = await llm.generate_structured(
            prompt="Test", output_schema=schema, system_prompt="System context"
        )

        assert isinstance(response, dict)


class TestClaudeProvider:
    """Test ClaudeProvider"""

    def test_claude_initialization(self):
        """Test Claude provider initialization"""
        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            llm = ClaudeProvider(
                api_key="test_key",
                model="claude-3-opus-20240229",
                default_max_tokens=2048,
            )

            assert llm.api_key == "test_key"
            assert llm.model == "claude-3-opus-20240229"
            assert llm.default_max_tokens == 2048
            mock_anthropic.assert_called_once_with(api_key="test_key")

    def test_claude_default_values(self):
        """Test Claude provider with default values"""
        with patch("src.intelligence.llm_provider.AsyncAnthropic"):
            llm = ClaudeProvider(api_key="test_key")

            assert llm.model == "claude-3-sonnet-20240229"
            assert llm.default_max_tokens == 4096

    @pytest.mark.asyncio
    async def test_claude_generate(self):
        """Test Claude generation"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Generated response text")]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 50
        mock_response.usage.output_tokens = 100
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key")
            response = await llm.generate(
                prompt="Test prompt", system_prompt="System context"
            )

            assert isinstance(response, LLMResponse)
            assert response.content == "Generated response text"
            assert response.model == "claude-3-sonnet-20240229"
            assert response.tokens_used == 150
            assert response.finish_reason == "end_turn"
            assert response.metadata["input_tokens"] == 50
            assert response.metadata["output_tokens"] == 100

    @pytest.mark.asyncio
    async def test_claude_generate_with_parameters(self):
        """Test Claude generation with various parameters"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Response")]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 20
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key")
            response = await llm.generate(
                prompt="Test",
                system_prompt="System",
                temperature=0.9,
                max_tokens=2000,
            )

            # Verify API was called with correct parameters
            call_kwargs = mock_client.messages.create.call_args.kwargs
            assert call_kwargs["temperature"] == 0.9
            assert call_kwargs["max_tokens"] == 2000
            assert call_kwargs["system"] == "System"

    @pytest.mark.asyncio
    async def test_claude_generate_default_max_tokens(self):
        """Test Claude uses default max_tokens when not specified"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Response")]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 20
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key", default_max_tokens=8192)
            await llm.generate(prompt="Test")

            # Verify default was used
            call_kwargs = mock_client.messages.create.call_args.kwargs
            assert call_kwargs["max_tokens"] == 8192

    @pytest.mark.asyncio
    async def test_claude_generate_error(self):
        """Test Claude generation error handling"""
        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(
                side_effect=Exception("API Error")
            )

            llm = ClaudeProvider(api_key="test_key")

            with pytest.raises(Exception, match="API Error"):
                await llm.generate(prompt="This will fail")

    @pytest.mark.asyncio
    async def test_claude_generate_structured(self):
        """Test Claude structured generation"""
        mock_json = {"name": "John", "age": 30}
        mock_response_text = json.dumps(mock_json)

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=mock_response_text)]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 50
        mock_response.usage.output_tokens = 30
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key")
            schema = {
                "type": "object",
                "properties": {"name": {"type": "string"}, "age": {"type": "number"}},
            }

            result = await llm.generate_structured(
                prompt="Generate a person", output_schema=schema
            )

            assert isinstance(result, dict)
            assert result["name"] == "John"
            assert result["age"] == 30

            # Verify temperature was lowered for structured output
            call_kwargs = mock_client.messages.create.call_args.kwargs
            assert call_kwargs["temperature"] == 0.3

    @pytest.mark.asyncio
    async def test_claude_generate_structured_with_system_prompt(self):
        """Test Claude structured generation with system prompt"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='{"test": "value"}')]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 10
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key")
            schema = {"type": "object"}

            result = await llm.generate_structured(
                prompt="Test",
                output_schema=schema,
                system_prompt="You are an expert",
            )

            assert isinstance(result, dict)
            # Verify system prompt was passed
            call_kwargs = mock_client.messages.create.call_args.kwargs
            assert call_kwargs["system"] == "You are an expert"

    @pytest.mark.asyncio
    async def test_claude_generate_structured_json_error(self):
        """Test Claude structured generation with invalid JSON"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="This is not valid JSON")]
        mock_response.model = "claude-3-sonnet-20240229"
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 10
        mock_response.stop_reason = "end_turn"

        with patch("src.intelligence.llm_provider.AsyncAnthropic") as mock_anthropic:
            mock_client = MagicMock()
            mock_anthropic.return_value = mock_client
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            llm = ClaudeProvider(api_key="test_key")
            schema = {"type": "object"}

            with pytest.raises(json.JSONDecodeError):
                await llm.generate_structured(
                    prompt="Test", output_schema=schema
                )


class TestLLMFactory:
    """Test LLM provider factory function"""

    def test_create_mock_llm(self):
        """Test creating mock LLM provider"""
        llm = create_llm_provider(provider="mock")
        assert isinstance(llm, MockLLMProvider)

    def test_create_claude_llm(self):
        """Test creating Claude LLM provider"""
        with patch("src.intelligence.llm_provider.AsyncAnthropic"):
            llm = create_llm_provider(
                provider="claude",
                api_key="test_key",
                model="claude-3-opus-20240229",
            )
            assert isinstance(llm, ClaudeProvider)
            assert llm.api_key == "test_key"
            assert llm.model == "claude-3-opus-20240229"

    def test_create_claude_default_model(self):
        """Test creating Claude with default model"""
        with patch("src.intelligence.llm_provider.AsyncAnthropic"):
            llm = create_llm_provider(provider="claude", api_key="test_key")
            assert llm.model == "claude-3-sonnet-20240229"

    def test_create_claude_without_api_key(self):
        """Test creating Claude without API key raises error"""
        with pytest.raises(ValueError, match="API key required"):
            create_llm_provider(provider="claude")

    def test_create_unknown_provider(self):
        """Test creating unknown provider raises error"""
        with pytest.raises(ValueError, match="Unknown LLM provider"):
            create_llm_provider(provider="unknown_provider")


@pytest.mark.integration
class TestLLMIntegration:
    """Integration tests for LLM (require API keys)"""

    @pytest.mark.requires_api_keys
    @pytest.mark.asyncio
    async def test_real_claude_generation(self):
        """
        Test with real Claude API (requires ANTHROPIC_API_KEY env var)
        This test is skipped in CI
        """
        import os

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            pytest.skip("ANTHROPIC_API_KEY not set")

        # This would test with real API
        # llm = ClaudeProvider(api_key=api_key)
        # response = await llm.generate("What is 2+2?")
        # assert response.content
        # assert "4" in response.content

        pytest.skip("Integration test - implement with real API")
