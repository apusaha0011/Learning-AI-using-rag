import pytest
from content_generation_api import _extract_units_topics_from_syllabus, _extract_fallback_topics


def test_extract_units_from_syllabus_simple():
    text = """
    Unit 1: Algebra
    Topic 1: Surds and quadratic functions
    Topic 2: Polynomials

    Unit 2: Calculus
    Topic 1: Limits
    Topic 2: Derivatives
    """
    units = _extract_units_topics_from_syllabus(text)
    assert isinstance(units, list)
    assert len(units) == 2
    assert units[0]['name'].startswith('Unit 1')
    assert any(t['name'].lower().startswith('surds') for t in units[0]['topics'])


def test_prune_malformed_unit_fragment():
    # Simulates the problematic fragment 'Unit 1: and Unit' followed by normal content
    text = """
    Unit 1: and Unit
    Unit 2: Geometry
    Topic 1: Angles and proofs
    """
    units = _extract_units_topics_from_syllabus(text)
    # The malformed Unit 1 should either be ignored or normalized; ensure Unit 2 present
    assert any('geometry' in u['name'].lower() for u in units)


def test_fallback_avoids_paragraph_fragments():
    # Long paragraph that should not be accepted as a single topic by fallback
    long_para = ("This unit introduces algebraic manipulation and detailed proofs "
                 "including many worked examples covering expansions, factorisation, "
                 "and long-form derivations spanning multiple sentences.")
    topics = _extract_fallback_topics(long_para, long_para)
    # Should return either empty or conservative defaults, but shouldn't return paragraph fragments
    assert isinstance(topics, list)
    for t in topics:
        assert len(t['name']) < 120
        # no very long single-topic names (avoid > 80 chars heading-like previews)
        assert len(t['name'].split()) <= 12


if __name__ == '__main__':
    pytest.main([__file__])
