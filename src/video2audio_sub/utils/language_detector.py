"""Language detection utilities for subtitles and videos."""

import re
from typing import Dict, List, Optional, Tuple, Any
try:
    from langdetect import detect, detect_langs, LangDetectException
except ImportError:
    # Fallback if langdetect not installed
    detect = None
    detect_langs = None
    LangDetectException = Exception

# Language code mapping
LANGUAGE_NAMES = {
    'en': 'English',
    'bn': 'Bangla',
    'hi': 'Hindi',
    'es': 'Spanish',
    'pt': 'Portuguese',
    'fr': 'French',
    'de': 'German',
    'ja': 'Japanese',
    'ko': 'Korean',
    'zh': 'Chinese',
    'ar': 'Arabic',
    'ru': 'Russian',
    'it': 'Italian',
    'nl': 'Dutch',
    'pl': 'Polish',
    'tr': 'Turkish',
    'vi': 'Vietnamese',
    'th': 'Thai',
    'id': 'Indonesian',
    'ms': 'Malay',
}

BANGLA_CHARS = set('অআইঈউঊঋএঐওঔকখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহািীুূৃেৈোৌ্যৎংঃঁ')


def detect_subtitle_language(text: str) -> Dict[str, any]:
    """Detect the language of subtitle text.
    
    Args:
        text: Subtitle text content
        
    Returns:
        Dictionary with language detection results:
            - primary_language: Main language code (e.g., 'en', 'bn')
            - primary_name: Language name
            - confidence: Detection confidence (0-1)
            - is_mixed: Whether multiple languages detected
            - languages: List of detected languages with confidence
    """
    if not text or len(text.strip()) < 10:
        return {
            'primary_language': 'unknown',
            'primary_name': 'Unknown',
            'confidence': 0.0,
            'is_mixed': False,
            'languages': [],
        }
    
    # Clean text - remove timestamps, numbers, special chars
    clean_text = re.sub(r'\d+:\d+:\d+[.,]\d+', '', text)
    clean_text = re.sub(r'<[^>]+>', '', clean_text)  # Remove HTML tags
    clean_text = re.sub(r'[^\w\s\u0080-\uFFFF]', ' ', clean_text)  # Keep Unicode
    clean_text = ' '.join(clean_text.split())  # Normalize whitespace
    
    if len(clean_text.strip()) < 10:
        return {
            'primary_language': 'unknown',
            'primary_name': 'Unknown',
            'confidence': 0.0,
            'is_mixed': False,
            'languages': [],
        }
    
    try:
        # Try to detect primary language
        if detect is None:
            raise LangDetectException("langdetect not installed")
        
        primary_lang = detect(clean_text)
        primary_name = LANGUAGE_NAMES.get(primary_lang, primary_lang.upper())
        
        # Get multiple language detections with confidence
        langs = detect_langs(clean_text) if detect_langs else []
        languages = [
            {
                'code': lang.lang,
                'name': LANGUAGE_NAMES.get(lang.lang, lang.lang.upper()),
                'confidence': lang.prob,
            }
            for lang in langs[:3]  # Top 3 languages
        ]
        
        # Check for code-switching (mixed languages)
        # If confidence is low or multiple languages have similar scores
        is_mixed = False
        if len(langs) > 1 and langs[0].prob < 0.85:
            # Check if second language has significant probability
            if langs[1].prob > 0.15:
                is_mixed = True
        elif primary_lang in ['bn', 'hi']:
            # For Bangla/Hindi, check for English mixing
            english_words = len(re.findall(r'\b[a-zA-Z]+\b', clean_text))
            total_words = len(clean_text.split())
            if total_words > 0 and english_words / total_words > 0.2:
                is_mixed = True
        
        # Special check for Banglish (Bangla + English)
        if contains_bangla(clean_text) and contains_english(clean_text):
            is_mixed = True
            # Prioritize Bangla if significant Bangla content
            bangla_ratio = count_bangla_chars(clean_text) / max(len(clean_text), 1)
            if bangla_ratio > 0.3:
                primary_lang = 'bn'
                primary_name = 'Bangla'
            else:
                primary_lang = 'en'
                primary_name = 'English'
        
        return {
            'primary_language': primary_lang,
            'primary_name': primary_name,
            'confidence': langs[0].prob if langs else 0.0,
            'is_mixed': is_mixed,
            'languages': languages,
        }
        
    except LangDetectException:
        # Fallback: simple heuristics
        if contains_bangla(clean_text):
            return {
                'primary_language': 'bn',
                'primary_name': 'Bangla',
                'confidence': 0.7,
                'is_mixed': contains_english(clean_text),
                'languages': [
                    {'code': 'bn', 'name': 'Bangla', 'confidence': 0.7}
                ],
            }
        elif contains_english(clean_text):
            return {
                'primary_language': 'en',
                'primary_name': 'English',
                'confidence': 0.7,
                'is_mixed': False,
                'languages': [
                    {'code': 'en', 'name': 'English', 'confidence': 0.7}
                ],
            }
        
        return {
            'primary_language': 'unknown',
            'primary_name': 'Unknown',
            'confidence': 0.0,
            'is_mixed': False,
            'languages': [],
        }


def contains_bangla(text: str) -> bool:
    """Check if text contains Bangla characters."""
    return bool(BANGLA_CHARS.intersection(text))


def contains_english(text: str) -> bool:
    """Check if text contains English words."""
    english_words = re.findall(r'\b[a-zA-Z]{2,}\b', text)
    return len(english_words) > 0


def count_bangla_chars(text: str) -> int:
    """Count Bangla characters in text."""
    return sum(1 for char in text if char in BANGLA_CHARS)


def detect_subtitle_file_language(subtitle_entries: List) -> Dict[str, any]:
    """Detect language from a list of subtitle entries.
    
    Args:
        subtitle_entries: List of SubtitleEntry objects or (start, end, text) tuples
        
    Returns:
        Dictionary with language detection results
    """
    # Combine all text from subtitle entries
    all_text = []
    for entry in subtitle_entries:
        if hasattr(entry, 'text'):
            all_text.append(entry.text)
        elif isinstance(entry, (list, tuple)) and len(entry) >= 3:
            all_text.append(entry[2])
    
    combined_text = ' '.join(all_text)
    
    # Sample if text is too long (langdetect works better with reasonable length)
    if len(combined_text) > 10000:
        # Take samples from different parts
        chunk_size = len(combined_text) // 5
        samples = [
            combined_text[:chunk_size],
            combined_text[chunk_size*2:chunk_size*3],
            combined_text[-chunk_size:],
        ]
        combined_text = ' '.join(samples)
    
    return detect_subtitle_language(combined_text)


def get_language_name(code: str) -> str:
    """Get human-readable language name from code.
    
    Args:
        code: Language code (e.g., 'en', 'bn', 'en-US')
        
    Returns:
        Language name (e.g., 'English', 'Bangla')
    """
    # Handle locale codes like 'en-US'
    base_code = code.split('-')[0].lower()
    return LANGUAGE_NAMES.get(base_code, code.upper())
