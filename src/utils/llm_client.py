"""
LLM Client for DeepSeek-V3 and Qwen3-V
"""
import os
import json
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class DeepSeekClient:
    """Client for DeepSeek-V3 text generation"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 8192,
    ):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        self.base_url = base_url or os.getenv(
            "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
        )
        self.temperature = temperature
        self.max_tokens = max_tokens

        if not self.api_key:
            raise ValueError(
                "DeepSeek API key not found. Set DEEPSEEK_API_KEY environment variable."
            )

        # Initialize OpenAI-compatible client
        from openai import OpenAI

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_format: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text using DeepSeek-V3

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            response_format: Optional format ('json' or None)
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            Generated text
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }

        # Add response format if JSON requested
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"DeepSeek API call failed: {str(e)}")

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Generate JSON response

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Override default temperature

        Returns:
            Parsed JSON object
        """
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            response_format="json",
            temperature=temperature,
        )

        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response: {str(e)}\nResponse: {response}")


class QwenVisionClient:
    """Client for Qwen3-VL-Flash multimodal understanding"""

    def __init__(self, api_key: Optional[str] = None):
        # 使用 DASHSCOPE_API_KEY 环境变量
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")

        if not self.api_key:
            print(
                "Warning: DashScope API key not found. Set DASHSCOPE_API_KEY environment variable. Vision analysis will be disabled."
            )
            self.enabled = False
        else:
            self.enabled = True
            # Import only if API key is available
            try:
                import dashscope

                self.dashscope = dashscope
                dashscope.api_key = self.api_key
            except ImportError:
                print("Warning: dashscope package not installed. Install with: pip install dashscope")
                self.enabled = False

    def analyze_image(self, image_path: str, prompt: str) -> str:
        """
        Analyze image using Qwen3-VL-Flash

        Args:
            image_path: Path to image file
            prompt: Analysis prompt

        Returns:
            Analysis result
        """
        if not self.enabled:
            return f"Vision analysis disabled (image: {image_path})"

        try:
            from dashscope import MultiModalConversation

            # 使用 qwen3-vl-flash 模型
            response = MultiModalConversation.call(
                model="qwen3-vl-flash",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"image": f"file://{image_path}"},
                            {"text": prompt},
                        ],
                    }
                ],
            )

            if response.status_code == 200:
                return response.output.choices[0].message.content[0]["text"]
            else:
                raise RuntimeError(f"Qwen API error: {response.message}")

        except Exception as e:
            raise RuntimeError(f"Qwen vision analysis failed: {str(e)}")


# Singleton instances
_deepseek_client = None
_qwen_client = None


def get_text_llm() -> DeepSeekClient:
    """Get singleton DeepSeek client"""
    global _deepseek_client
    if _deepseek_client is None:
        _deepseek_client = DeepSeekClient()
    return _deepseek_client


def get_vision_llm() -> QwenVisionClient:
    """Get singleton Qwen vision client"""
    global _qwen_client
    if _qwen_client is None:
        _qwen_client = QwenVisionClient()
    return _qwen_client
