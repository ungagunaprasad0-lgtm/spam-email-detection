"""Shared deterministic preprocessing; no downloaded NLTK resources required."""
import html
import re
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser

from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style'}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {'script', 'style'}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def strip_html(text):
    parser = TextExtractor()
    parser.feed(text)
    return html.unescape(' '.join(parser.parts))


def parse_email(raw: bytes) -> str:
    """Read subject and body, excluding routing headers and attachments."""
    message = BytesParser(policy=policy.default).parsebytes(raw)
    body = message.get_body(preferencelist=('plain', 'html'))
    content = ''
    if body is not None:
        payload = body.get_payload(decode=True)
        if payload:
            charset = body.get_content_charset() or 'utf-8'
            try:
                content = payload.decode(charset, errors='replace')
            except LookupError:
                content = payload.decode('utf-8', errors='replace')
            if body.get_content_type() == 'text/html':
                content = strip_html(content)
    return f"{message.get('Subject', '')}\n{content}".strip()


_stemmer = PorterStemmer()


def preprocess(text: str) -> str:
    text = strip_html(text).lower()
    text = re.sub(r'https?://\S+|www\.\S+', ' urltoken ', text)
    text = re.sub(r'\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b', ' emailtoken ', text)
    text = re.sub(r'\b\d+(?:[.,]\d+)*\b', ' numbertoken ', text)
    return ' '.join(_stemmer.stem(word) for word in re.findall(r'[a-z]{2,}', text)
                    if word not in ENGLISH_STOP_WORDS)
