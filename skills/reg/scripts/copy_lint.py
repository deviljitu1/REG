"""Copy, claim and colour checks for REG posts.

Universal quality rules apply to every brand. Each brand adds its own rules
from brand.json: never_claim, banned_words, allow_words, prices_policy,
banned_amounts, name_on_art, aliases and palette avoid_full_canvas/never_use.
"""

import re
import unicodedata

# Universal AI-cliche words and phrases (references/quality-rules.md).
SLOP_TERMS = (
    r'delve', r'tapestry', r'testament', r'pivotal', r'realm', r'elevate', r'unlock', r'unleash', r'empower',
    r'seamless(?:ly)?', r'leverag(?:e|ing)', r'harness', r'robust', r'game[- ]changer', r'level up',
    r'supercharge', r'journey', r'embark', r'foster', r'underscore', r'showcase', r'crucial', r'vital',
    r'intricate', r'ever[- ]evolving', r'fast[- ]paced', r"in today'?s", r'in a world where',
    r'dive (?:in|deep)', r'buckle up', r"here'?s the (?:thing|kicker|truth)",
    r'the truth is', r'let that sink in', r'read that again', r'plot twist',
    r'nobody talks about', r'viral formula', r'the algorithm (?:loves|hates)',
    r'guaranteed', r'10x', r'hey guys', r'in conclusion', r'in summary', r'to sum up',
    r'at the end of the day', r"it'?s (?:important|worth) (?:to note|noting)",
    r"whether you'?re", r'imagine a world', r'serves as', r'stands as',
    r'experts (?:say|agree)', r'studies show', r'research (?:shows|suggests)',
)

BANNED_SYMBOLS_PATTERN = re.compile(r'[—→≈✅🚀✨💡👉🔥]')

NEGATIVE_PARALLELISM_PATTERN = re.compile(
    r"(?:it'?s|this is)n'?t\s+(?:just\s+|about\s+)?[^.]{1,40}\.\s*(?:it'?s|this is)|"
    r'not just\s+[^,]{1,40},\s*but\b',
    re.IGNORECASE,
)

ON_ART_SOURCE_LABEL = re.compile(
    r'^\s*(?:sources?|references?|citations?|credits?|courtesy|data source|image credit|from)\s*[:：]',
    re.IGNORECASE | re.MULTILINE,
)
ON_ART_DISCLAIMER = re.compile(
    r'\b(?:not (?:legal(?: or tax)?|tax|financial) advice|for (?:educational|informational) purposes only|'
    r'disclaimer\s*[:：])',
    re.IGNORECASE,
)

AMOUNT_PATTERN = re.compile(
    r'(₹|\$|€|£|(?<![A-Za-z])(?:rs\.?|inr)(?![A-Za-z]))\s*(\d[\d,]*(?:\.\d+)?)',
    re.IGNORECASE,
)
CURRENCY = {'₹': '₹', '$': '$', '€': '€', '£': '£', 'rs': '₹', 'rs.': '₹', 'inr': '₹'}


WORD = re.compile(r"[^\W\d_][\w'&-]*")
SENTENCE_BREAK = re.compile(r'[.?!:;|\n\u2022\u2013\u201c\u201d"()]+')
CALENDAR_NAMES = {
    'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday',
    'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
    'September', 'October', 'November', 'December',
}

APOSTROPHES = str.maketrans({'\u2019': "'", '\u2018': "'", '\u02bc': "'", '\u2032': "'"})


def _clean(text: str) -> str:
    """Compose accents (NFC) and straighten curly apostrophes so phrases match as typed."""
    return unicodedata.normalize('NFC', text).translate(APOSTROPHES)


def _slop_pattern(allow_words: list[str]) -> re.Pattern | None:
    allowed = [w.lower() for w in allow_words]
    terms = [t for t in SLOP_TERMS if not any(re.fullmatch(t, a, re.IGNORECASE) for a in allowed)]
    return re.compile(r'\b(?:' + '|'.join(terms) + r')\b', re.IGNORECASE) if terms else None


def _literal(phrase: str) -> re.Pattern:
    """Match a phrase literally, case-insensitively, at word edges where it has them."""
    phrase = _clean(phrase)
    start = r'(?<!\w)' if re.match(r'\w', phrase) else ''
    end = r'(?!\w)' if re.search(r'\w$', phrase) else ''
    body = r'[\s\-]+'.join(re.escape(part) for part in phrase.split())
    return re.compile(start + body + end, re.IGNORECASE)


def normalize_amount(text: str) -> str:
    """'Rs. 1,80,000' -> '₹180000'; '$49.00' -> '$49'; '$49.50' -> '$49.5'."""
    match = AMOUNT_PATTERN.search(text)
    if not match:
        return ''
    symbol = CURRENCY[match.group(1).lower()]
    number = match.group(2).replace(',', '')
    if '.' in number:
        number = number.rstrip('0').rstrip('.')
    return symbol + number


def find_amounts(text: str) -> list[str]:
    return [normalize_amount(m.group(0)) for m in AMOUNT_PATTERN.finditer(text)]


def _confirmed_amounts(brand: dict) -> set[str]:
    found = set()
    for fact in brand.get('facts', []):
        if fact.get('confirmed') is True:
            found.update(find_amounts(fact['text']))
    return found


def lint_on_art_sources(headline: str, body: str) -> list[str]:
    """Catch explicit credits and disclaimers on artwork, for every brand."""
    if ON_ART_SOURCE_LABEL.search(f'{headline}\n{body}'):
        return ['Source names, references and credits belong in captions/research notes, never on artwork.']
    if ON_ART_DISCLAIMER.search(f'{headline}\n{body}'):
        return ['Disclaimers belong in captions, never on artwork.']
    return []


def lint_copy(text: str, brand: dict, owner_supplied_amounts=()) -> list[str]:
    """Universal and brand rules for any copy (artwork text or caption)."""
    text = _clean(text)
    errors = []
    slop = _slop_pattern(brand.get('allow_words', []))
    match = slop.search(text) if slop else None
    if match:
        errors.append(f'Banned AI-cliche phrase "{match.group(0)}" (quality-rules.md; a brand can allow it with allow_words).')
    symbol = BANNED_SYMBOLS_PATTERN.search(text)
    if symbol:
        errors.append(f'Banned symbol "{symbol.group(0)}" (no em dash, arrow or emoji bullets).')
    if NEGATIVE_PARALLELISM_PATTERN.search(text):
        errors.append('Banned "It is not X. It is Y." / "Not just X, but Y." pattern.')

    for field in ('never_claim', 'banned_words'):
        for phrase in brand.get(field, []):
            if phrase.strip() and _literal(phrase).search(text):
                errors.append(f'"{phrase}" is in this brand\'s {field} list.')

    amounts = find_amounts(text)
    banned = {normalize_amount(a) for a in brand.get('banned_amounts', [])}
    allowed = _confirmed_amounts(brand) | {normalize_amount(a) for a in owner_supplied_amounts}
    policy = brand.get('prices_policy', 'owner_supplied_only')
    for amount in amounts:
        if amount in banned:
            errors.append(f'{amount} is in this brand\'s banned_amounts.')
        elif policy == 'never':
            errors.append(f'{amount}: this brand\'s prices_policy is never (no amounts in content).')
        elif policy == 'owner_supplied_only' and amount not in allowed:
            errors.append(f'{amount} is not a confirmed fact or owner-supplied amount (prices_policy owner_supplied_only).')
    return errors


def _given_names(brand: dict) -> list[str]:
    """Wording the brand gave us, which keeps its own capitals and punctuation."""
    facts = [f['text'] for f in brand.get('facts', []) if f.get('confirmed') is True]
    return [_clean(t) for t in [brand.get('name', ''), *brand.get('aliases', []), *brand.get('markets', []),
                                *brand.get('allow_words', []), *facts] if t.strip()]


def _exclamations(text: str, brand: dict) -> int:
    """Exclamation marks in the text, not counting ones inside a name the brand gave."""
    text = _clean(text)
    for name in _given_names(brand):
        if '!' in name:
            text = re.sub(re.escape(name), '', text, flags=re.IGNORECASE)
    return len(re.findall('[!\uff01]', text))


def is_title_case(headline: str, brand: dict) -> bool:
    """True when a sentence in the headline Capitalises Every Main Word.

    Each sentence's first word, acronyms, days, months and the brand's own names don't count.
    It needs three more capitalised words and no plain lowercase main word, so a headline
    with a person's or place's name in it passes.
    """
    known = {w for name in _given_names(brand) for w in WORD.findall(name)} | CALENDAR_NAMES
    for sentence in SENTENCE_BREAK.split(_clean(headline)):
        words = [w for w in WORD.findall(sentence)[1:] if w not in known and sum(c.isupper() for c in w) < 2]
        main = [w for w in words if w[0].isupper() and len(w) > 1 or len(w) > 3]
        if len(main) >= 3 and all(w[0].isupper() for w in main):
            return True
    return False


def lint_caption(caption: str, brand: dict, owner_supplied_amounts=()) -> list[str]:
    """All checks for a caption."""
    errors = lint_copy(caption, brand, owner_supplied_amounts)
    if _exclamations(caption, brand) > 1:
        errors.append('More than one exclamation mark in the caption (quality-rules.md allows one).')
    return errors


def lint_slide(headline: str, body: str, background: str, brand: dict, owner_supplied_amounts=()) -> list[str]:
    """All checks for one slide's visible text and background colour."""
    text = _clean(f'{headline}\n{body}')
    errors = lint_on_art_sources(headline, body)
    if not brand.get('name_on_art', True):
        for name in [brand['name'], *brand.get('aliases', [])]:
            if name.strip() and _literal(name).search(text):
                errors.append(f'"{name}" on artwork: this brand has name_on_art false.')
                break
    errors.extend(lint_copy(text, brand, owner_supplied_amounts))
    if _exclamations(text, brand):
        errors.append('No exclamation marks on slides (quality-rules.md).')
    if is_title_case(headline, brand):
        errors.append(f'Title Case headline "{" ".join(headline.split())}": write it as a normal sentence. '
                      'If the capitals are a real name, add that name to the brand\'s allow_words.')
    palette = brand.get('palette', {})
    colour = background.upper()
    if colour in {c.upper() for c in palette.get('never_use', [])}:
        errors.append(f'Background {background} is in this brand\'s palette never_use list.')
    elif colour in {c.upper() for c in palette.get('avoid_full_canvas', [])}:
        errors.append(f'Background {background} is in avoid_full_canvas: use it as an accent or tint, not a full background.')
    return errors
