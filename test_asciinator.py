"""Regression tests for Unicode font variants in the default ASCII converter."""

from __future__ import unicode_literals

import unittest

import asciinator


class FontVariantTests(unittest.TestCase):
    def setUp(self):
        previous = asciinator.elinks
        self.addCleanup(setattr, asciinator, 'elinks', previous)
        asciinator.elinks = None

    def test_mixed_fonts_and_digits(self):
        # Bold A, italic b, monospace c, double-struck 1, sans-serif 2.
        text = '\U0001d400\U0001d44f\U0001d68c\U0001d7d9\U0001d7e4'
        self.assertEqual(asciinator.my_simple_asciinator(text), 'Abc12')

    def test_letterlike_symbols_and_existing_replacements(self):
        # Script B, italic h and double-struck C live outside the mathematical block.
        text = '\u201c\u212c\u210e\u2102\u201d\u2014\u2026'
        self.assertEqual(asciinator.my_simple_asciinator(text), '"BhC"-...')

    def test_reserved_italic_h_slot_and_last_monospace_digit(self):
        # U+1D455 is unassigned since italic h already exists at U+210E.
        text = '\U0001d455\u210e\U0001d7ff'
        self.assertEqual(asciinator.my_simple_asciinator(text), '\U0001d455h9')

    def test_unrelated_compatibility_characters_are_preserved(self):
        # Superscript, fraction, circled digit, ligature, Greek alpha and information emoji.
        text = '\xb2 \xbd \u2460 \ufb01 \U0001d6c2 \u2139\ufe0f'
        self.assertEqual(asciinator.my_simple_asciinator(text), text)

    def test_explicit_mapping_remains_in_control(self):
        text = '\U0001d400\U0001d401'
        self.assertEqual(asciinator.my_simple_asciinator(text, {'\U0001d400': 'x'}), 'x\U0001d401')
