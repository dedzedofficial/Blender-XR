"""Run every test script, each in its own process, on any desktop system.

    python scripts/run_tests.py --blender "C:/Program Files/.../blender.exe"
    pip install bpy==5.2.2 && python scripts/run_tests.py

Without --blender it uses the 'bpy' module installed in this Python. Package
checks are included once scripts/build.py has produced the installer ZIP.
"""
import argparse
import os
import runpy
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_one(path):
    """Child process: hard-exit afterwards, as bpy teardown crashes on 4.2."""
    import bpy  # noqa: F401  Provides bmesh and mathutils to the test.
    sys.argv = [path]
    code = 0
    try:
        runpy.run_path(path, run_name='__main__')
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else int(bool(exc.code))
    except BaseException:
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--blender', help='Blender executable; default is the bpy module')
    parser.add_argument('--one', help=argparse.SUPPRESS)
    parser.add_argument('names', nargs='*', help='only run tests whose name contains this text')
    args = parser.parse_args()
    if args.one:
        run_one(args.one)
    tests = [path for path in sorted((ROOT / 'tests').glob('test_*.py'))
             if not args.names or any(name in path.name for name in args.names)]
    failed = []
    for path in tests:
        if path.name == 'test_platform_package.py':
            if not list((ROOT / 'dist').glob('*.zip')):
                print('SKIP', path.name, '(run scripts/build.py first)')
                continue
            command = [sys.executable, str(path)]
        elif args.blender:
            command = [args.blender, '--background', '--factory-startup',
                       '--python-exit-code', '1', '--python', str(path)]
        else:
            command = [sys.executable, __file__, '--one', str(path)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, errors='replace')
        print('ok  ' if result.returncode == 0 else 'FAIL', path.name, flush=True)
        if result.returncode:
            failed.append(path.name)
            print((result.stdout + result.stderr)[-4000:], flush=True)
    print('{} passed, {} failed'.format(len(tests) - len(failed), len(failed)))
    return bool(failed)


if __name__ == '__main__':
    sys.exit(main())
