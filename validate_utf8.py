#!/usr/bin/env python
# -*- coding: us-ascii -*-
# vim:ts=4:sw=4:softtabstop=4:smarttab:expandtab
#
"""GitJournal silently hides non-utf-8 files.
Super confusing when/if this happens.

Sanity check all (file pattern files).

Python 3 or 2

Poor mans https://github.com/clach04/unicode_dentist

Ideas:
 * flag to append the text "invalid utf8 in this file" to end of files
     * assuming not already at EOF
"""

import argparse
import glob
import os
import sys

try:
    # out of box default Windows support better than alive_progress, but still not perfect end up with ? output
    import tqdm  # pip install tqdm ; https://github.com/tqdm/tqdm
except ImportError:
    tqdm = None
try:
    raise ImportError
    # no support for non-context-manager usage
    # out of box default Windows output display not great
    import alive_progress  # pip install -U "alive_progress<2" ; https://github.com/rsalmei/alive-progress?tab=readme-ov-file#python-end-of-life-notice
except ImportError:
    alive_progress = None
# alternatively check out https://github.com/pavdmyt/yaspin - spinner
# alternatively manually implement a dumb spinner?
# Also check out rich.progress which has a nice, ascii-only progress bar

is_win = sys.platform.startswith('win')
extensions_to_check = ['.md', '.txt']

non_ascii_message = 'Consider using force_into_utf8.py  asciinator.py or manually fix'


def walker(
    directory_name,
    process_file_function=None,
    process_dir_function=None,
    extra_params_dict=None,
):
    """extra_params_dict optional dict to be passed into process_file_function() and process_dir_function()

    def process_file_function(full_path, extra_params_dict=None)
        extra_params_dict = extra_params_dict or {}
    """
    extra_params_dict or {}
    if tqdm:  # can not perform bool conditional on "t" :-( ; TypeError: bool() undefined when iterable == total == None
        # t = tqdm.tqdm()
        t = tqdm.tqdm(desc='Walking files', unit=' files', ascii=True)  # progress bar
        # t = tqdm.tqdm(unit=' files', ascii=True)  # progress bar
    else:
        t = None
    if False and alive_progress:  # Disabled due to call later not working, expects a context manager
        # TODO debug and/or try https://www.reddit.com/r/learnpython/comments/ozny83/how_to_use_context_manager_without_with/
        bar = alive_progress.alive_bar()
    else:
        bar = None
    # TODO scandir instead... would be faster - but for py2.7 requires external lib
    for root, subdirs, files in os.walk(directory_name):
        if process_file_function:
            for filepath in files:
                full_path = os.path.join(root, filepath)
                if t is not None:
                    t.update()
                if bar:
                    bar()
                process_file_function(full_path, extra_params_dict=extra_params_dict)
        if process_dir_function:
            for sub in subdirs:
                full_path = os.path.join(root, sub)
                if t is not None:
                    t.update()
                if bar:
                    # next(bar)()  # failed
                    bar(skipped=False)
                process_dir_function(full_path, extra_params_dict=extra_params_dict)


def per_file_function_callback(full_path, extra_params_dict=None):
    # NOTE does directory ignoring here, would be more efficient in walker()

    # print('full_path %r' % full_path)
    # potentiall ignore git (TODO hg, svn, ...) irrespective of `ignore_directory_list`
    # git_dir = os.sep + '.git' + os.sep  # just to be sure?
    # Take a look at https://geoff.greer.fm/2016/09/26/ignore/ .ignore file
    ignore_directory_list = extra_params_dict.get(
        'ignore_directory_list', []
    )  # list of full directory name (not an extract)
    for x in ignore_directory_list:
        tmp_name = os.sep + x + os.sep  # only match whole directory path rather than a fragment
        if tmp_name in full_path:
            return

    # if 'Games2' in full_path:
    #    import pdb  ; pdb.set_trace()

    check_this_one = False
    for extension in extensions_to_check:
        if full_path.endswith(extension):
            check_this_one = True
            break

    if check_this_one:
        # print(full_path)
        check_file(full_path)
        extra_params_dict['counter'] += 1


# Defaults come from the environment, command line flags (if any) override them
# in main(). Environment variable semantics are unchanged: present and non-empty
# means set.
stop_on_invalid_encoding = False
if os.environ.get('STOP_ON_BAD_ENCODING'):
    stop_on_invalid_encoding = True
if os.environ.get('DO_NOT_STOP'):
    stop_on_invalid_encoding = False
file_encoding = os.environ.get('FILE_ENCODING', 'utf-8')
global_bad_file_counter = 0


def check_file(filename):
    # import time ; time.sleep(1)  # DEBUG sleep 1 second
    f = open(filename, 'rb')
    d = f.read()
    f.close()
    # offset = 2424
    # print('%r' % d[offset - 10:offset + 10])
    # import pdb; pdb.set_trace()
    try:
        s = d.decode(file_encoding)
    except UnicodeDecodeError:
        global global_bad_file_counter
        global_bad_file_counter += 1
        print('%s is not %s' % (filename, file_encoding))
        if stop_on_invalid_encoding:
            print(non_ascii_message)
            raise  # re-raise for now, potential to skip and carry on processing with warning only


def main(argv=None):
    if argv is None:
        argv = sys.argv

    print('Python %s on %s' % (sys.version.replace('\n', ' '), sys.platform.replace('\n', ' ')))

    """Usage:
    No Parameters

        validate_utf8.py

    When called with no parameters will **recursively** search current path for *.md and *.txt files (see `extensions_to_check`) and check if they are valid utf-8.
      * Some directories will be ignored (for example .git), see `ignore_directory_list` for more details.
      * By default the file scan does NOT stop on the first "bad" file, it carries on and reports a count at the end.
      * Use `--stop-on-bad-encoding` (or operating system environment variable `STOP_ON_BAD_ENCODING`) to STOP on the first bad file.
      * Use `--no-stop` (or operating system environment variable `DO_NOT_STOP`) to force carry on, overrides `STOP_ON_BAD_ENCODING`.
      * Encoding to check can be specified with `--encoding` (or operating system environment variable `FILE_ENCODING`).
      * Command line flags take precedence over environment variables.
    examples:

        env FILE_ENCODING=us-ascii ./validate_utf8.py
        env FILE_ENCODING=us-ascii DO_NOT_STOP=true ./validate_utf8.py

        export FILE_ENCODING=us-ascii
        py -3 validate_utf8.py

        set FILE_ENCODING=us-ascii
        py -3 validate_utf8.py

        py -3 validate_utf8.py --encoding us-ascii --no-stop
        py -3 validate_utf8.py -e us-ascii --stop-on-bad-encoding

    With Parameters
        validate_utf8.py pattern1 [pattern2]

    When called with params will use those as wild cards searches and then check ONLY those. Can also use non-wild card arguments.
    Example:

        validate_utf8.py *.md *.txt
    NOTE this is NOT recursive (see no parameter mode)
    """
    global stop_on_invalid_encoding
    global file_encoding

    parser = argparse.ArgumentParser(
        prog='validate_utf8.py',
        description='Check that files are valid in the expected encoding (default utf-8).',
        epilog='With no file patterns, recursively checks *.md and *.txt in the current directory. '
        'With file patterns, checks only those files (not recursive). '
        'Flags take precedence over the FILE_ENCODING, STOP_ON_BAD_ENCODING and DO_NOT_STOP environment variables.',
    )
    parser.add_argument(
        'patterns',
        nargs='*',
        metavar='PATTERN',
        help='file names or wild card patterns to check (not recursive); omit to recursively scan the current directory',
    )
    parser.add_argument(
        '-e',
        '--encoding',
        metavar='ENCODING',
        default=None,
        help='encoding to validate against, default utf-8 (environment variable FILE_ENCODING)',
    )
    stop_group = parser.add_mutually_exclusive_group()
    stop_group.add_argument(
        '--stop-on-bad-encoding',
        dest='stop_on_bad_encoding',
        action='store_const',
        const=True,
        default=None,
        help='stop at the first file that fails to decode (environment variable STOP_ON_BAD_ENCODING)',
    )
    stop_group.add_argument(
        '--no-stop',
        '--do-not-stop',
        dest='stop_on_bad_encoding',
        action='store_const',
        const=False,
        help='carry on after a bad file and report a total count at the end (environment variable DO_NOT_STOP)',
    )
    args = parser.parse_args(argv[1:])

    if args.encoding is not None:
        file_encoding = args.encoding
    if args.stop_on_bad_encoding is not None:
        stop_on_invalid_encoding = args.stop_on_bad_encoding

    if is_win:
        filenames = []
        for filename_pattern in args.patterns:
            filenames += glob.glob(filename_pattern)
    else:
        filenames = args.patterns

    # doit()
    # ./validate_utf8.py  *.md *.txt
    # py -3 validate_utf8.py  *.md *.txt
    print('%d files to check explictly' % len(filenames))
    # print(filenames)
    if filenames:
        if alive_progress:
            # currently py3 only, TODO look to add calls to older alive_progress.alive_bar() API
            # also crappy Windows support out of box
            filenames = alive_progress.alive_it(
                filenames
            )  # progress bar - NOTE needs min version 2, which means Python3 only
        elif tqdm:
            # filenames = tqdm.tqdm(filenames)  # progress bar
            filenames = tqdm.tqdm(filenames, desc='Checking list', unit=' files', ascii=True)  # progress bar
            # filenames = tqdm.tqdm(filenames, unit=' files', ascii=True)  # progress bar
        for filename_counter, filename in enumerate(filenames):
            # TODO progress log
            check_file(filename)
    else:
        print('recursively checking')
        # print('ERROR No files to check')
        # raise NotImplementedError('ERROR No files to check')
        extra_params_dict = {
            'counter': 0,
            'ignore_directory_list': [
                '.git',
                '.hg',
                '__pycache__',
                '.mozilla',
                '.cache',
            ],  # ignore directory list, TODO consider .ignore file support
        }

        dir_name = '.'
        print('checking %s recursively' % dir_name)
        walker(
            dir_name,
            process_file_function=per_file_function_callback,
            extra_params_dict=extra_params_dict,
        )
        filename_counter = extra_params_dict['counter']
        # print('checked %d files' % extra_params_dict['counter'])
        print('checked %d files' % filename_counter)

    if not stop_on_invalid_encoding and global_bad_file_counter:
        print('BAD %d files' % global_bad_file_counter)
        print(non_ascii_message)

    return 0


if __name__ == '__main__':
    sys.exit(main())
