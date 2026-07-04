import re

test_cases = [
    'Exponentia l functions',
    'Logarithm s and logarithmic function s',
    'Trigonometr y'
]

def canonicalize(s):
    print(f'\nOriginal: {repr(s)}')
    s = s.strip()
    s = re.sub(r'\s+', ' ', s)
    print(f'After normalize: {repr(s)}')
    for i in range(3):
        before = s
        s = re.sub(r"\b([a-zA-Z]{3,})\s+([a-z])\b", r"\1\2", s)
        if before != s:
            print(f'After OCR fix iteration {i+1}: {repr(s)}')
    s = re.sub(r'\s+', ' ', s)
    s = s.strip(' .-–—')
    print(f'Final: {repr(s)}')
    return s

for test in test_cases:
    result = canonicalize(test)
    print(f'=> {result}')
