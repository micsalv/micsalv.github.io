"""Esecuzione dei controlli di sviluppo con metadati riproducibili, non collaudo ufficiale."""
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    result = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def snapshot():
    if not shutil.which('git'):
        return {'Git': 'non disponibile'}
    try:
        return {
            'Git': git('--version'),
            'Commit HEAD': git('rev-parse', 'HEAD'),
            'Tree HEAD': git('rev-parse', 'HEAD^{tree}'),
            'Tree docs': git('rev-parse', 'HEAD:docs'),
            'Working tree': 'dirty' if git('status', '--porcelain=v1') else 'clean',
        }
    except subprocess.CalledProcessError:
        return {'Git': 'repository/HEAD non disponibile'}


def run(command):
    print('\n> ' + ' '.join(map(str, command)), flush=True)
    return subprocess.run(command, cwd=ROOT).returncode


def main():
    start = snapshot()
    print('SALVEMINI / LAB — controlli automatizzati di sviluppo', flush=True)
    print('Data UTC:', datetime.now(timezone.utc).isoformat())
    print('Ambiente:', platform.platform())
    print('Python:', platform.python_version())
    for key, value in start.items():
        print(f'{key}: {value}')
    node = shutil.which('node')
    print('Node:', subprocess.check_output([node, '--version'], text=True).strip() if node else 'non disponibile; test Node non eseguiti', flush=True)
    commands = [
        [sys.executable, 'tools/validate-catalog.py'],
        [sys.executable, 'tools/sync-site.py', '--check'],
        [sys.executable, '-W', 'default', '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
    ]
    if node:
        commands.append([node, '--test', 'tests/test_catalog_url.cjs'])
    for command in commands:
        if run(command) != 0:
            return 1
    end = snapshot()
    print('\nMetadati finali invariati:', start == end, flush=True)
    return 0 if start == end else 1


if __name__ == '__main__':
    sys.exit(main())
