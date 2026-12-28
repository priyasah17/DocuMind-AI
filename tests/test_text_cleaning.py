def clean(text):
    return ' '.join(text.split())

def test_clean_collapses_whitespace():
    assert clean('a  b\n c') == 'a b c'

def test_clean_empty():
    assert clean('   ') == ''
