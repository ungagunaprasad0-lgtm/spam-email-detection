import pandas as pd
import pytest
from src.data_collection import clean_dataset
from src.feature_extraction import create_vectorizer
from src.predict import Predictor
from src.preprocessing import parse_email, preprocess


def test_html_normalization():
    result = preprocess('<p>WINNING prizes</p><script>invisibleword</script> https://example.com user@example.com')
    assert 'invisibleword' not in result
    assert 'urltoken' in result and 'emailtoken' in result
    assert preprocess('THE and of !!!') == ''


def test_mime_excludes_headers_and_attachments():
    raw = (b'Subject: Project meeting\r\nX-Spam-Status: Yes\r\nMIME-Version: 1.0\r\n'
           b'Content-Type: multipart/mixed; boundary=part\r\n\r\n--part\r\n'
           b'Content-Type: text/plain; charset=utf-8\r\n\r\nTeam agenda\r\n--part\r\n'
           b'Content-Type: text/plain\r\nContent-Disposition: attachment; filename="secret.txt"\r\n\r\n'
           b'attachmentword\r\n--part--')
    text = parse_email(raw)
    assert 'Project meeting' in text and 'Team agenda' in text
    assert 'X-Spam' not in text and 'attachmentword' not in text


def test_unknown_charset_falls_back():
    assert 'Hello' in parse_email(b'Content-Type: text/plain; charset=unknown-charset\n\nHello')


def test_clean_dataset_removes_duplicates_and_conflicts():
    words = ['apple', 'banana', 'cherry', 'date', 'elderberry', 'fig', 'grape', 'honeydew', 'kiwi', 'lemon', 'mango', 'nectarine']
    rows = [{'text': f'{label} {word}', 'label': label} for label in ['ham', 'spam'] for word in words]
    rows += [rows[0], {'text': 'conflicting message', 'label': 'ham'}, {'text': 'conflicting message', 'label': 'spam'}, {'text': None, 'label': 'ham'}]
    result = clean_dataset(pd.DataFrame(rows))
    assert len(result) == 24
    assert not result.text.str.contains('conflicting').any()


def test_invalid_schema_and_labels():
    with pytest.raises(ValueError, match='columns'):
        clean_dataset(pd.DataFrame({'wrong': [1]}))
    with pytest.raises(ValueError, match='Labels'):
        clean_dataset(pd.DataFrame({'text': ['sample'], 'label': ['unknown']}))


def test_inference_does_not_refit(model_path):
    predictor = Predictor(model_path)
    vocabulary = predictor.pipeline.named_steps['tfidf'].vocabulary_.copy()
    assert predictor.predict('free cash prize')['prediction'] == 'SPAM'
    assert predictor.predict('team meeting agenda')['prediction'] == 'LEGITIMATE'
    assert predictor.pipeline.named_steps['tfidf'].vocabulary_ == vocabulary
    assert 'No known vocabulary' in predictor.predict('zzzzqqqqyyyy')['warning']
    with pytest.raises(ValueError):
        predictor.predict('!!!')


def test_test_only_tokens_do_not_enter_vocabulary():
    vectorizer = create_vectorizer().fit(['team meeting', 'cash prize'])
    vectorizer.transform(['xylophone'])
    assert 'xylophon' not in vectorizer.vocabulary_


def test_precomputed_cleanup_matches_restored_pipeline():
    raw = ['Team meeting tomorrow https://example.com', 'Win cash prizes!']
    vectorizer = create_vectorizer().set_params(preprocessor=None)
    expected = vectorizer.fit_transform([preprocess(text) for text in raw])
    vectorizer.set_params(preprocessor=preprocess)
    actual = vectorizer.transform(raw)
    assert (abs(expected - actual) > 1e-12).nnz == 0
