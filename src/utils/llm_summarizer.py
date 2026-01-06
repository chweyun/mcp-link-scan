"""
LLM Summarizer - Summarize text using Llama3 via Ollama
"""
import os
import logging
import asyncio
import aiohttp
import re
from typing import Optional

# Import prompt variables
from src.prompts import (
    VIDEO_SUMMARIZE_SYSTEM,
    VIDEO_SUMMARIZE_USER_TEMPLATE,
    TEXT_SUMMARIZE_SYSTEM,
    TEXT_SUMMARIZE_USER_TEMPLATE
)

logger = logging.getLogger(__name__)

# Ollama API endpoint (default: local)
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")


async def summarize_with_llama3(
    text: str, 
    max_length: Optional[int] = None,
    content_type: str = "video"
) -> str:
    """
    Summarize text using Llama3 via Ollama
    
    Args:
        text: Text to summarize
        max_length: Maximum length of summary (optional)
        content_type: Type of content - "video" or "text" (default: "video")
        
    Returns:
        str: Summarized text
    """
    if not text or not text.strip():
        logger.warning("Empty text provided for summarization")
        return text
    
    original_length = len(text)
    logger.info(f"Starting summarization ({content_type}) - Input text length: {original_length} characters")
    logger.debug(f"Input text preview: {text[:200]}...")
    
    # Truncate text if too long (Ollama has token limits)
    # Rough estimate: 1 token ≈ 4 characters
    max_input_length = 8000  # ~2000 tokens
    if len(text) > max_input_length:
        logger.warning(f"Text too long ({len(text)} chars), truncating to {max_input_length} chars")
        text = text[:max_input_length] + "..."
    
    # Load prompts based on content type
    if content_type == "text":
        system_prompt = TEXT_SUMMARIZE_SYSTEM
        user_prompt = TEXT_SUMMARIZE_USER_TEMPLATE.format(text=text)
    else:  # default to video
        system_prompt = VIDEO_SUMMARIZE_SYSTEM
        user_prompt = VIDEO_SUMMARIZE_USER_TEMPLATE.format(text=text)
    
    full_prompt = f"{system_prompt}\n\n{user_prompt}"
    
    logger.info(f"Calling Ollama API at {OLLAMA_API_URL} with model {OLLAMA_MODEL}")
    logger.debug(f"Prompt length: {len(full_prompt)} characters")
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info("Sending request to Ollama API...")
            async with session.post(
                f"{OLLAMA_API_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                    }
                },
                timeout=aiohttp.ClientTimeout(total=300)  # 5 minute timeout
            ) as response:
                logger.info(f"Received response from Ollama API - Status: {response.status}")
                
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Ollama API error: {response.status} - {error_text}")
                    raise Exception(f"Ollama API error: {response.status}")
                
                result = await response.json()
                summary = result.get("response", "").strip()
                summary_length = len(summary)
                
                logger.info(f"Summarization completed - Summary length: {summary_length} characters")
                logger.debug(f"Summary preview: {summary[:200]}...")
                
                if not summary:
                    logger.warning("Empty summary from Ollama, returning original text")
                    return text
                
                # Enforce 24k character limit (PlayMCP policy requirement)
                MAX_RESPONSE_SIZE = 24 * 1024  # 24k characters
                if summary_length > MAX_RESPONSE_SIZE:
                    logger.warning(f"Summary exceeds 24k limit ({summary_length} chars), truncating to {MAX_RESPONSE_SIZE} chars")
                    summary = summary[:MAX_RESPONSE_SIZE - 3] + "..."
                    summary_length = len(summary)
                
                logger.info(f"Successfully summarized: {original_length} chars -> {summary_length} chars")
                return summary
                
    except asyncio.TimeoutError as e:
        logger.error(f"Ollama API timeout after 300 seconds: {str(e)}")
        logger.warning("Falling back to original text (Ollama timeout)")
        return text
    except aiohttp.ClientError as e:
        logger.error(f"Network error connecting to Ollama: {str(e)}")
        logger.warning("Falling back to original text (Ollama not available)")
        return text
    except Exception as e:
        logger.error(f"Error summarizing with Llama3: {str(e)}", exc_info=True)
        logger.warning("Falling back to original text")
        return text


async def check_ollama_available() -> bool:
    """
    Check if Ollama is available
    
    Returns:
        bool: True if Ollama is available, False otherwise
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{OLLAMA_API_URL}/api/tags",
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                return response.status == 200
    except Exception:
        return False

