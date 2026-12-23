# Unicode Dentist

# -*- coding: cp-1252 -*-

Is it safe!?
[Marathon Man - do not click on this if you are squeamish!](https://www.youtube.com/watch?v=avNraWT8CSI)

  * Is this file US-ASCII (7 bit) safe?
  * Is this file UTF-8 safe?
  * Is this file cp1252 safe?
  * Is this file ... safe?


## Tools

Python 3.x and 2.7 (maybe 2.x?) tools:

  * unicode_dentist.py - Python 3 or 2 - find invalid **bytes** in a single file, will report statistics and context
  * wildcard_unicode_dentist.py - same as above but handles multiple files in a list (potentially with wild cards, even under Microsoft Windows)
  * line_check.py - display lines that are not in the expected encoding, along with line number and final "bad" line number count
  * validate_utf8.py - Python 3 or 2 - check if files are encoded correctly or not, bool pass or fail, use unicode_dentist.py or line_check.py to determine problem(s)
  * force_into_utf8.py - Python 3 ONLY - force file from encoding (possibly moji-bake with both cp1252 and utf-8) into utf-8
  * asciinator.py - Python 3 or 2 - attempt to force a file into 7-bit us-ascii (potentially use force_into_utf8.py, then asciinator.py)
  * force_into_ascii.py - Python 3 ONLY - force file from encoding (possibly moji-bake with both cp1252 and utf-8) into 7-bit us-ascii, similar to force_into_utf8.py

## Examples

Run on this readme.

### line_check example

    $ ./line_check.py us-ascii README.md
    README.md:
    28:'Euro symbol: \x80'
    29:'Copyright symbol: \xa9'
    30:'Euro symbol (again): \x80'
    48:'    README.md:10: 128 \x80 @ 152'
    50:'    Euro symbol: \x80'
    52:'    README.md:11: 169 \xa9 @ 171'
    54:'    Copyright symbol: \xa9'
    56:'    README.md:12: 128 \x80 @ 193'
    58:'    Euro symbol (again): \x80'
    61:'    169 0xa9 not valid us-ascii character \xa9 occurrences 1'
    62:'    128 0x80 not valid us-ascii character \x80 occurrences 2'
    11 problem lines in README.md


### unicode_dentist example

Example usage:

    python unicode_dentist.py unicode_dentist.py
    python unicode_dentist.py README.md

Euro symbol: €
Copyright symbol: ©
Euro symbol (again): €

Sample output pure US-ASCII file:

    C:\tmp>unicode_dentist.py unicode_dentist.py
    ['C:\\tmp\\unicode_dentist.py', 'unicode_dentist.py']
    2
    expected_encoding: us-ascii
    'unicode_dentist.py' is valid us-ascii

Sample output non ASCII:

    C:\>unicode_dentist.py README.md
    ['C:\\unicode_dentist.py', 'README.md']
    2
    expected_encoding: us-ascii
    us-ascii '\xa9'
    us-ascii '\x80'
    README.md:10: 128 € @ 152
    'Euro symbol: \x80'
    Euro symbol: €

    README.md:11: 169 © @ 171
    'Copyright symbol: \xa9'
    Copyright symbol: ©

    README.md:12: 128 € @ 193
    'Euro symbol (again): \x80'
    Euro symbol (again): €

    ========= character table =========
    169 0xa9 not valid us-ascii character © occurrences 1
    128 0x80 not valid us-ascii character € occurrences 2
    =================================================================

### validate_utf8 example

    env FILE_ENCODING=us-ascii DO_NOT_STOP=true ./validate_utf8.py
    env FILE_ENCODING=us-ascii DO_NOT_STOP=true ./validate_utf8.py  README.md  validate_utf8.py

Command line flags (these take precedence over the `FILE_ENCODING`, `STOP_ON_BAD_ENCODING` and `DO_NOT_STOP` environment variables):

    ./validate_utf8.py --help
    ./validate_utf8.py --encoding us-ascii --no-stop
    ./validate_utf8.py -e us-ascii --stop-on-bad-encoding
    ./validate_utf8.py --no-stop README.md validate_utf8.py

  * `-e`, `--encoding ENCODING` - encoding to validate against, default `utf-8`
  * `--stop-on-bad-encoding` - stop at the first bad file (re-raises the decode error)
  * `--no-stop` (alias `--do-not-stop`) - keep going and report the bad file count at the end (this is the default)

Default behavior is unchanged: a plain `./validate_utf8.py` recursively checks the current directory and does NOT stop on the first bad file.

## Development / linting

Optional developer tooling. The tools themselves are plain executables, **no virtual env is needed** -
`ruff` and `prek` are both self-contained native binaries.

### Prerequisites

Both are single-file executables, manually installed (the pre-commit config deliberately does NOT download them,
see the comment on the `repo: local` block). Grab them from:

  * ruff - https://github.com/astral-sh/ruff/releases
  * prek - https://github.com/j178/prek/releases

Then put both `ruff.exe` and `prek.exe` somewhere on `PATH`, for example:

    mkdir -p ~/bin
    cp ruff.exe prek.exe ~/bin/

No venv, and no `pip install` required - the exes do not import Python. Verify with:

    ruff --version
    prek --version

### Installing the git hooks

The hooks are NOT active in a fresh clone. Enable them once per clone:

    prek install

`default_install_hook_types` is `[pre-commit, pre-push]`, so this installs both stages; the explicit
`--hook-type pre-commit --hook-type pre-push` flags shown in `.pre-commit-config.yaml` are only needed to override that.

### Running the checks

    prek run                 # changed/staged files
    prek run --all-files     # everything
    prek run -vvv            # verbose tracing (log always written to ~/.cache/prek/prek.log)

To run the linters directly:

    ruff check .
    ruff format --check .    # or: ruff format .   to fix
    ruff check --fix .       # applies the safe automatic fixes

Config lives in `ruff.toml` (`line-length = 130`, `target-version = "py37"`, single quotes).

### Notes and caveats

  * The `repo: builtin` block is a prek extension and is NOT understood by upstream pre-commit, so prek is required
    despite the "pre-commit ONLY for backwards compat" comments.
  * The ruff hooks use `language: system` with `entry: ruff format`, so ruff must be on `PATH` or the hook fails.
    They are currently marked "not to be enforced yet" and the `ruff check` lint hook is commented out.
  * On Microsoft Windows, prek 0.4.4 erroneously flags `check-shebang-scripts-are-executable`
    (https://github.com/j178/prek/issues/2213). If a newer prek still trips on it, skip just that hook:

        SKIP=check-shebang-scripts-are-executable prek run --all-files

    or persist it with `export SKIP=check-shebang-scripts-are-executable`.
  * As of writing the code base is not lint-clean (`ruff check .` reports errors and several files would be
    reformatted), which is why those hooks are not enforced yet.
  * Cache/log locations are outside version control: ruff writes `.ruff_cache/` (it drops its own `.gitignore`
    inside, so it is ignored automatically) and prek writes `~/.cache/prek/prek.log`.

### Encoding hazard - README.md is intentionally NOT utf-8

This file is deliberately cp1252 encoded (see the `# -*- coding: cp-1252 -*-` marker near the top, and note that it
doubles as the sample non-ASCII file for the examples above). It contains raw `0x80` (euro) and `0xa9` (copyright)
bytes that are NOT valid utf-8, by design.

That means the usual "read the file as text, change a string, write it back" round trip will silently corrupt it:
each of those bytes decodes to U+FFFD and re-encodes as the 3 byte sequence `EF BF BD`, so the damage is lossy and
spreads to the whole file even if you only edited an unrelated ASCII line. Use `./validate_utf8.py README.md` to see
the current state - it is expected to report this file as not utf-8.

When editing, preserve the bytes: append or patch in binary mode rather than rewriting the file as text, and prefer
ASCII-only content for anything new. After editing, sanity check with:

    ./validate_utf8.py README.md     # still reports "not utf-8", as expected
    git diff README.md               # should show ONLY your intended lines

If `git diff` shows unrelated Euro / Copyright lines changing, the round trip corrupted the file - restore it with
`git checkout -- README.md` and redo the edit byte safely.

