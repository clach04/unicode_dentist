#!/usr/bin/env python
# -*- coding: utf-8 -*-
# vim:ts=4:sw=4:softtabstop=4:smarttab:expandtab
#
"""MS Word (and other similar tools that use the same editor control, Outlook, Excel etc.
replace standard 7-bit US-ASCII characters with "pretty" characters that are not portable.

Find them and destroy them!

The default mappings also turn mathematical font variants of Latin letters
and digits (bold, italic, monospace, etc.) back into plain ASCII.

Sample Usage:

    python asciinator.py FILENAME
    python asciinator.py FILENAME cp1252
    python asciinator.py FILENAME cp1252  > FILENAME_ascii
    python asciinator.py FILENAME cp1252 FILENAME_ascii
    python asciinator.py FILENAME cp1252 -u  # use input filename as output

Ideas:
  * generate mappings for different encodings then apply to binary files (not Unicode strings), e.g. fix mixed encodings files (do utf-8, then cp1252, etc.)
  * Force utf-8 tool, do above and for any bytes above 127 (decimal) decode each (non-utf8 char) as cp1252 (failing that latin1) and force to utf-8 version
      * bascically a "smart" (or dumb..) replacement function - backslashreplace
            my_bytes = b'utf8 \xc2\xa9 win1252 \xa9'
            print(my_bytes.decode('utf-8', errors='backslashreplace'))
            See force_into_utf8.py
"""

from __future__ import unicode_literals

import os
import re
import sys
import unicodedata

# import pdb ; pdb.set_trace()
# http://jwilk.net/software/python-elinks
try:
    if not os.environ.get('USE_ELINKS'):
        raise ImportError
    """Reasons to NOT use elinks
    cp1252 / win152 - 0xA0 - nbsp - non-breaking space - becomes "*" start in elinks
    c-cidilla ends up as two characters
    GBP currency symbol becomes becomes -L-
    """
    import elinks  # https://github.com/jwilk-archive/python-elinks
except ImportError:
    elinks = None


# I prefer the mappings in here compared with elinks.
# defaults to html
global_mappings_dict = {
    '“': '"',  # 201C  LEFT DOUBLE QUOTATION MARK
    '”': '"',  # 201D  RIGHT DOUBLE QUOTATION MARK
    '‘': "'",  # 2018  LEFT SINGLE QUOTATION MARK
    '’': "'",  # 2019  RIGHT SINGLE QUOTATION MARK
    '–': '-',  # 2013  EN DASH
    '—': '-',  # 2014  EM DASH
    '\u2011': '-',  # U+2011   NON-BREAKING HYPHEN
    # u'©': u'&copy;',  # 00A9  COPYRIGHT SIGN
    # u'©': u'(c)',  #  00A9  COPYRIGHT SIGN
    # u'®': u'&reg;',  # 00AE  REGISTERED SIGN
    # u'®': u'(R)',  # 00AE  REGISTERED SIGN
    # u'\xa0': u'&nbsp;',  # 'NO-BREAK SPACE' (U+00A0)
    # u'\xa0': u' ',  # 'NO-BREAK SPACE' (U+00A0)
    '\xa3': 'GBP',  # Unicode Character British Currency Pound Sign (U+00A3)
    '\xa6': '|',  # Vertical bar / Broken bar (U+00A6)
    '\u20ac': 'EUR',  # Unicode Character British Currency Euro Symbol (U+20AC)
    '\xd7': 'x',  # Unicode Character Multiplication Sign (U+00D7)
    '\xad': '-',  # 'soft hyphen' (U+00AD) -- &shy;
    '\u00b0': ' degrees ',  # Degrees o symbol superscript - Degree Sign U+00B0
    '·': '-',  # cp1252 0xb7 U+00B7 MIDDLE DOT
    '\u2022': '-',  # U+2022 Bullet  - tempted to use '*' here... TODO review
    '\u00e2': 'a',  # a^ -- Latin Small Letter A with Circumflex U+00E2
    '\xe9': 'e',  # U+00e9 Latin Small Letter E with Acute
    '\u200e': '',  # U+200e left-to-right mark (LRM) is a control character (an invisible formatting character)
    '\u2026': '...',  # U+2026  a horizontal ellipsis
    '\u2192': '->',  # U+2192  Rightwards Arrow
    '\u2197': 'FIXME_NEA_U+2197',  # U+2197  North East Arrow
    '\u22c5': '.',  # U+22C5 Dot Operator
    '\u23bf': 'L',  # U+23bf Dentistry Symbol Light Vertical and Bottom Right  # TODO consider "+"?
    '\u2500': '-',  # U+2500 Box Drawings Light Horizontal
    '\u2502': '|',  # U+2502 Box Drawings Light Vertical
    '\u2514': '+',  # U+2514 BOX DRAWINGS LIGHT UP AND RIGHT
    '\u251c': '+',  # U+251c Box Drawings Light Vertical and Right
    '\u276f': '>',  # U+276f Heavy Right-Pointing Angle Quotation Mark Ornament
    '≈': '~=',  # U+2248 Almost Equal To  - TODO decide if '~=' or '~'
    '≠': '!=',  # U+2260 Not Equal To
    '\uff08': '(',  # U+FF08  Fullwidth Left Parenthesis
    '\uff09': ')',  # U+FF09  Fullwidth Right  Parenthesis
    '\ufffd': '**?**',  # U+FFFD Replacement Character
    # outside BMP
    # These escaped ones for emoji silently fail :-( Only literal works with Python 3.12.5 under Windows (not tested anywhere else)
    ##  '\u1f61c': ';-p',  # U+1f61c Face with Stuck-Out Tongue and Winking Eye - emoji
    ## u'\u1f61c': ';-p',  # U+1f61c Face with Stuck-Out Tongue and Winking Eye - emoji
    # This literal works BUT need to decide if this conversion is wanted, by default disabled (if going to do this, should handle more emjoi than just the one)
    # u'😜': ';-p',  # U+1f61c Face with Stuck-Out Tongue and Winking Eye - emoji
}

if os.environ.get('USE_HTML'):
    global_mappings_dict['©'] = '&copy;'  #  00A9  COPYRIGHT SIGN
    global_mappings_dict['®'] = '&reg;'  # 00AE  REGISTERED SIGN
    global_mappings_dict['™'] = '&trade;'  # TRADE MARK SIGN (U+2122)
    global_mappings_dict['\xa0'] = '&nbsp;'  # 'NO-BREAK SPACE' (U+00A0)
    global_mappings_dict['\u202f'] = '&nbsp;'  # Narrow No-Break Space (NNBSP) (U+202F)
    # global_mappings_dict[] =
elif os.environ.get('NO_HTML', True):  # noqa: PLW1508 - bool sentinel reads clearer than '1'
    global_mappings_dict['©'] = '(c)'  #  00A9  COPYRIGHT SIGN
    global_mappings_dict['®'] = '(R)'  # 00AE  REGISTERED SIGN
    global_mappings_dict['™'] = '(TM)'  # TRADE MARK SIGN (U+2122)
    global_mappings_dict['\xa0'] = ' '  # 'NO-BREAK SPACE' (U+00A0)
    global_mappings_dict['\u202f'] = ' '  # Narrow No-Break Space (NNBSP) (U+202F)
    # global_mappings_dict[] =


def _narrow_math_alphabet():
    """On narrow Python 2 builds lookup() handles pairs, but decomposition() does not."""
    variants = {}
    styles = (
        'BOLD',
        'ITALIC',
        'BOLD ITALIC',
        'SCRIPT',
        'BOLD SCRIPT',
        'FRAKTUR',
        'BOLD FRAKTUR',
        'DOUBLE-STRUCK',
        'SANS-SERIF',
        'SANS-SERIF BOLD',
        'SANS-SERIF ITALIC',
        'SANS-SERIF BOLD ITALIC',
        'MONOSPACE',
    )
    for plain in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789':
        name = unicodedata.name(plain).replace('LATIN ', '').replace('LETTER ', '')
        for style in styles:
            try:
                variants[unicodedata.lookup('MATHEMATICAL %s %s' % (style, name))] = plain
            except KeyError:
                # Some letters predate the block, and only some styles have digits.
                pass
    return variants


# Include the older Letterlike Symbols used to complete the mathematical alphabets.
if sys.maxunicode == 0xFFFF:
    _font_pattern = re.compile('[\u2100-\u214f]|\ud835[\udc00-\udfff]')
    _narrow_variants = _narrow_math_alphabet()
else:
    _font_pattern = re.compile('[\u2100-\u214f\U0001d400-\U0001d7ff]')


def _plain_font(match):
    """Strip font styling only when the underlying character is an ASCII letter or digit."""
    char = match.group()
    if len(char) == 2:
        return _narrow_variants.get(char, char)
    # Keep the information symbol (often followed by an emoji variation selector).
    if char != '\u2139' and unicodedata.decomposition(char).startswith('<font> '):
        plain = unicodedata.normalize('NFKC', char)
        if len(plain) == 1 and ord(plain) < 128 and plain.isalnum():
            return plain
    return char


def my_simple_asciinator(in_str, mappings_dict=None):
    """Simple replacement of limited number of characters.

    Supplying a custom mapping bypasses the default font conversions.

    @param in_str should already be a Unicode string type (NOTE this is NOT asserted/checked/enforced)
    """
    mappings_dict = mappings_dict or global_mappings_dict

    if mappings_dict is global_mappings_dict:
        in_str = _font_pattern.sub(_plain_font, in_str)

    if elinks:
        result = in_str.encode('us-ascii', 'elinks')  # NOTE requires elinks import above to succeed
        result = result.decode('us-ascii')  # back to string
        return result

    result = in_str
    for char_to_replace in mappings_dict:
        # if char_to_replace == u'\202F':
        #    import pdb; pdb.set_trace()
        result = result.replace(char_to_replace, mappings_dict[char_to_replace])
    return result


def read_file_write_out(filename, encoding='utf-8', out_filename=None):
    """Dump to stdout or write to out_filename, assuming successful conversion into 7-bit us-ascii"""
    encoding = encoding or 'utf-8'
    f = open(filename, 'rb')
    data = f.read()
    f.close()
    data = data.decode(encoding)

    data = data.replace('\r', '')  # strip windows newlines

    # print('*' * 65)
    data = my_simple_asciinator(data)  # NB returns Unicode string type, may not really be ASCII
    # data = data.encode('ASCII')
    # print(data,)
    r"""
    f = open(r'c:\tmp\d.txt', 'wb')
    f.write(data)
    f.close()
    """
    if out_filename:
        # import pdb; pdb.set_trace()
        data = data.encode('us-ascii')
        f = open(out_filename, 'wb')
        f.write(data)
        f.close()
    else:
        sys.stdout.write(data)
    # print('*' * 65)


def doit():
    test_data = """

# different endash, emdash, hyphens

–
—

# different quotes

“66 and 99 quotes”

‘6 and 9 quotes’

# Symbols


TODO:

  * © copyright
  * ® registered trademark
  * pi?

"""
    print('*' * 65)
    print(my_simple_asciinator(test_data))  # NB returns Unicode string type, may not really be ASCII
    print('*' * 65)

    try:
        print(test_data.encode('ASCII', 'elinks'))  # NOTE requires elinks import above to succeed
    except LookupError:
        print('elinks needed for this demo/test')
    # print('*' * 65)


def main(argv=None):
    if argv is None:
        argv = sys.argv

    try:
        filename = argv[1]
    except IndexError:
        filename = None

    try:
        encoding = argv[2]
    except IndexError:
        encoding = None  # will default to utf-8

    try:
        out_filename = argv[3]  # due to way read_file_write_out() reads entire file, this can be the same filename as input
        if out_filename == '-u':
            # use input filename as output
            out_filename = filename
    except IndexError:
        out_filename = None  # write to stdout

    if filename:
        read_file_write_out(filename, encoding=encoding, out_filename=out_filename)
    else:
        doit()

    return 0


if __name__ == '__main__':
    sys.exit(main())
