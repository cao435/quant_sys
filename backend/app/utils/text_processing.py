"""
Text processing utilities for cleaning and preparing text content.
"""
import re
import unicodedata
from typing import List, Dict, Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    """
    if not text:
        return ""
    
    try:
        # Normalize unicode characters
        text = unicodedata.normalize('NFKD', text)
        
        # Remove or replace problematic characters
        text = text.replace('\ufeff', '')  # Remove BOM
        text = text.replace('\x00', '')    # Remove null bytes
        
        # Fix common OCR issues
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)  # Add space between lowercase and uppercase
        text = re.sub(r'(\w)([^\w\s])', r'\1 \2', text)   # Add space before punctuation
        
        # Normalize whitespace
        text = re.sub(r'\r\n', '\n', text)     # Windows line endings
        text = re.sub(r'\r', '\n', text)       # Old Mac line endings
        text = re.sub(r'\n{3,}', '\n\n', text) # Multiple newlines to double
        text = re.sub(r'[ \t]{2,}', ' ', text) # Multiple spaces to single
        text = re.sub(r'^\s+', '', text, flags=re.MULTILINE)  # Leading whitespace
        text = re.sub(r'\s+$', '', text, flags=re.MULTILINE)  # Trailing whitespace
        
        # Fix hyphenated words across lines
        text = re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', text)
        
        # Remove excessive spacing around punctuation
        text = re.sub(r'\s*([.!?:;,])\s*', r'\1 ', text)
        text = re.sub(r'\s+([.!?])', r'\1', text)  # No space before sentence endings
        
        # Fix spacing around parentheses and brackets
        text = re.sub(r'\s*\(\s*', ' (', text)
        text = re.sub(r'\s*\)\s*', ') ', text)
        text = re.sub(r'\s*\[\s*', ' [', text)
        text = re.sub(r'\s*\]\s*', '] ', text)
        
        # Clean up quotes
        text = re.sub(r'[""]', '"', text)  # Normalize quotes
        text = text.replace(''', "'").replace(''', "'")  # Normalize apostrophes
        
        # Remove repeated punctuation
        text = re.sub(r'([.!?]){2,}', r'\1', text)
        
        # Clean up mathematical expressions
        text = re.sub(r'(\d)\s*([+\-*/=])\s*(\d)', r'\1 \2 \3', text)
        
        # Remove isolated single characters (except 'a', 'I')
        text = re.sub(r'\b(?![aI])[a-zA-Z]\b', '', text)
        
        # Final cleanup
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Triple newlines to double
        text = text.strip()
        
        return text
        
    except Exception as e:
        logger.error(f"Error cleaning text: {e}")
        return text

def extract_sections(text: str) -> List[Dict[str, Any]]:
    """
    Extract sections from academic paper text.
    """
    sections = []
    
    try:
        # Common section patterns
        patterns = [
            # Numbered sections: "1. Introduction", "2.1 Background"
            r'(?:^|\n)\s*(\d+(?:\.\d+)*)\s*\.?\s+([A-Z][^\n]{3,80})\s*(?:\n|$)',
            # Uppercase sections: "INTRODUCTION", "RELATED WORK"
            r'(?:^|\n)\s*([A-Z][A-Z\s]{3,40})\s*(?:\n|$)',
            # Title case sections: "Introduction", "Related Work"
            r'(?:^|\n)\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,5})\s*(?:\n|$)'
        ]
        
        for pattern_idx, pattern in enumerate(patterns):
            matches = re.finditer(pattern, text, re.MULTILINE)
            
            for match in matches:
                if pattern_idx == 0:  # Numbered sections
                    number = match.group(1)
                    title = match.group(2).strip()
                else:  # Non-numbered sections
                    number = None
                    title = match.group(1).strip()
                
                # Filter out common false positives
                if title.lower() in ['figure', 'table', 'eq', 'equation']:
                    continue
                
                if len(title) < 3 or len(title) > 80:
                    continue
                
                sections.append({
                    'number': number,
                    'title': title,
                    'start_pos': match.start(),
                    'pattern_type': pattern_idx
                })
        
        # Remove duplicates and sort by position
        sections = list({s['start_pos']: s for s in sections}.values())
        sections.sort(key=lambda x: x['start_pos'])
        
        # Add content to sections
        for i, section in enumerate(sections):
            start_pos = section['start_pos']
            end_pos = sections[i + 1]['start_pos'] if i + 1 < len(sections) else len(text)
            
            # Extract content between sections
            content = text[start_pos:end_pos].strip()
            
            # Remove the section header from content
            lines = content.split('\n')
            if lines:
                lines = lines[1:]  # Skip header line
            content = '\n'.join(lines).strip()
            
            section['content'] = content
            section['word_count'] = len(content.split())
            section['char_count'] = len(content)
        
        return sections
        
    except Exception as e:
        logger.error(f"Error extracting sections: {e}")
        return []

def extract_abstract(text: str) -> Optional[str]:
    """
    Extract abstract from paper text.
    """
    try:
        # Common abstract patterns
        patterns = [
            r'(?:^|\n)\s*(?:Abstract|ABSTRACT)\s*[:\-.]?\s*(.*?)(?=\n\s*(?:Keywords|Introduction|1\.|I\.|$))',
            r'(?:^|\n)\s*(.*?)(?=\n\s*(?:Keywords|Introduction|1\.|I\.))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                abstract = match.group(1).strip()
                
                # Clean abstract
                abstract = re.sub(r'\n+', ' ', abstract)
                abstract = re.sub(r'\s+', ' ', abstract)
                
                # Validate abstract length
                if 50 <= len(abstract) <= 3000:
                    return abstract
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting abstract: {e}")
        return None

def extract_keywords(text: str) -> List[str]:
    """
    Extract keywords from paper text.
    """
    try:
        keywords = []
        
        # Look for explicit keywords section
        patterns = [
            r'(?:Keywords?|Key words?)[:.\s]*(.*?)(?:\n\n|\n[A-Z]|$)',
            r'(?:Index terms?)[:.\s]*(.*?)(?:\n\n|\n[A-Z]|$)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                keywords_text = match.group(1).strip()
                
                # Split by common separators
                keyword_list = re.split(r'[,;·•\n]', keywords_text)
                
                for keyword in keyword_list:
                    keyword = keyword.strip()
                    if keyword and len(keyword) > 1:
                        # Remove numbers and special characters
                        keyword = re.sub(r'^[\d\s\-•·]+', '', keyword)
                        keyword = re.sub(r'[\d\s\-•·]+$', '', keyword)
                        
                        if keyword and 2 <= len(keyword) <= 50:
                            keywords.append(keyword)
                
                break
        
        return keywords[:20]  # Limit to 20 keywords
        
    except Exception as e:
        logger.error(f"Error extracting keywords: {e}")
        return []

def extract_references(text: str) -> List[str]:
    """
    Extract references from paper text.
    """
    try:
        references = []
        
        # Find references section
        ref_patterns = [
            r'(?:^|\n)\s*(?:References|REFERENCES|Bibliography|BIBLIOGRAPHY)\s*\n(.*?)(?:\n\s*(?:Appendix|APPENDIX|$))',
            r'(?:^|\n)\s*(?:References|REFERENCES|Bibliography|BIBLIOGRAPHY)\s*\n(.*?)$'
        ]
        
        ref_text = None
        for pattern in ref_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                ref_text = match.group(1)
                break
        
        if not ref_text:
            return []
        
        # Split references by common patterns
        ref_splits = [
            r'\n\s*\[\d+\]',  # [1], [2], etc.
            r'\n\s*\d+\.',    # 1., 2., etc.
            r'\n(?=[A-Z][a-z]+,?\s+[A-Z]\.)',  # Author names
        ]
        
        for split_pattern in ref_splits:
            refs = re.split(split_pattern, ref_text)
            if len(refs) > 2:  # If we found multiple references
                references = [ref.strip() for ref in refs if ref.strip()]
                break
        
        # Clean and validate references
        cleaned_refs = []
        for ref in references:
            ref = re.sub(r'\n+', ' ', ref)
            ref = re.sub(r'\s+', ' ', ref)
            ref = ref.strip()
            
            # Basic validation
            if len(ref) > 30 and len(ref) < 1000:
                cleaned_refs.append(ref)
        
        return cleaned_refs[:100]  # Limit to 100 references
        
    except Exception as e:
        logger.error(f"Error extracting references: {e}")
        return []

def detect_language(text: str) -> str:
    """
    Detect the language of the text.
    Simple heuristic-based detection.
    """
    try:
        # Count common English words
        english_words = {
            'the', 'and', 'of', 'to', 'in', 'is', 'it', 'you', 'that', 'he',
            'was', 'for', 'on', 'are', 'as', 'with', 'his', 'they', 'i', 'at',
            'be', 'this', 'have', 'from', 'or', 'one', 'had', 'by', 'word',
            'but', 'not', 'what', 'all', 'were', 'we', 'when', 'your', 'can',
            'said', 'there', 'each', 'which', 'she', 'do', 'how', 'their'
        }
        
        words = re.findall(r'\b[a-z]+\b', text.lower())
        if not words:
            return 'unknown'
        
        english_count = sum(1 for word in words if word in english_words)
        english_ratio = english_count / len(words)
        
        if english_ratio > 0.1:
            return 'english'
        else:
            return 'other'
            
    except Exception as e:
        logger.error(f"Error detecting language: {e}")
        return 'unknown'

def calculate_readability_score(text: str) -> float:
    """
    Calculate a simple readability score based on sentence and word length.
    """
    try:
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        words = text.split()
        if not words:
            return 0.0
        
        # Calculate metrics
        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        # Simple readability score (inverse of complexity)
        # Lower scores indicate higher complexity
        score = 100 - (avg_sentence_length * 2) - (avg_word_length * 5)
        score = max(0, min(100, score))  # Clamp between 0 and 100
        
        return round(score, 2)
        
    except Exception as e:
        logger.error(f"Error calculating readability score: {e}")
        return 0.0

def extract_mathematical_expressions(text: str) -> List[str]:
    """
    Extract mathematical expressions from text.
    """
    try:
        expressions = []
        
        # LaTeX-style math expressions
        latex_patterns = [
            r'\$\$(.+?)\$\$',  # Display math
            r'\$(.+?)\$',      # Inline math
            r'\\begin\{equation\}(.+?)\\end\{equation\}',
            r'\\begin\{align\}(.+?)\\end\{align\}',
        ]
        
        for pattern in latex_patterns:
            matches = re.findall(pattern, text, re.DOTALL)
            expressions.extend(matches)
        
        # Clean expressions
        cleaned_expressions = []
        for expr in expressions:
            expr = expr.strip()
            if len(expr) > 2 and len(expr) < 200:
                cleaned_expressions.append(expr)
        
        return cleaned_expressions[:50]  # Limit to 50 expressions
        
    except Exception as e:
        logger.error(f"Error extracting mathematical expressions: {e}")
        return []
