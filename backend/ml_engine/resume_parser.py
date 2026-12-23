import pymupdf
import re
from os import PathLike
from typing import BinaryIO, List, Union

COMMON_SKILLS = [
    'python', 'java', 'c++', 'c#', 'javascript', 'typescript', 'html', 'css',
    'react', 'angular', 'vue', 'django', 'flask', 'spring', 'node.js', 'sql',
    'mysql', 'postgresql', 'mongodb', 'docker', 'kubernetes', 'aws', 'azure',
    'machine learning', 'data science', 'nlp', 'pandas', 'numpy', 'scikit-learn',
    'git', 'linux', 'agile', 'scrum'
]

def extract_text_from_pdf(pdf_source: Union[str, PathLike, BinaryIO, bytes]) -> str:
    """Extract text from a path or storage-backed PDF stream."""
    if isinstance(pdf_source, (bytes, bytearray)):
        document = pymupdf.open(stream=bytes(pdf_source), filetype="pdf")
    elif hasattr(pdf_source, "read"):
        document = pymupdf.open(stream=pdf_source.read(), filetype="pdf")
    else:
        document = pymupdf.open(pdf_source)

    with document:
        return " ".join(page.get_text("text") for page in document)

def extract_skills_from_text(text: str) -> List[str]:
    """Extract skills from text by matching against a predefined list"""
    text = text.lower()
    extracted_skills = set()

    # Check for direct string matches in the text
    for skill in COMMON_SKILLS:
        if re.search(r'\b' + re.escape(skill) + r'\b', text):
            extracted_skills.add(skill)

    return list(extracted_skills)

def parse_resume(pdf_source: Union[str, PathLike, BinaryIO, bytes]) -> dict:
    """Main function to parse resume and return structured data"""
    text = extract_text_from_pdf(pdf_source)
    if not text.strip():
        return {}

    skills = extract_skills_from_text(text)

    return {
        "text_snippet": text[:500] + "...",
        "skills": skills
    }
