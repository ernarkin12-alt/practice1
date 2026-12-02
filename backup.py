import hashlib
import json
import shutil
import tarfile
import time
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path('company_data')
BACKUP_DIR = Path('backups')
KEEP_LAST = 7

def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

def make_manifest(folder):
    return {p.relative_to(folder).as_posix(): sha256(p) for p in sorted(folder.rglob('*')) if p.is_file()}

def manifest_path(archive):
    return archive.with_suffix('').with_suffix('.json')

def create_backup():
    if not SOURCE.is_dir():
        raise FileNotFoundError('Сначала запустите make_test_data.py')
    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    archive = BACKUP_DIR / f'backup_{stamp}.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        tar.add(SOURCE, arcname=SOURCE.name)
    manifest = {'created': stamp, 'archive_sha256': sha256(archive), 'files': make_manifest(SOURCE)}
    manifest_path(archive).write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    size = sum(p.stat().st_size for p in SOURCE.rglob('*') if p.is_file())
    print(f'[OK] Создан {archive.name}, файлов: {len(manifest["files"])}')
    print(f'Исходный размер: {size} байт; архив: {archive.stat().st_size} байт; сжатие: {size/archive.stat().st_size:.2f} раз')
    return archive

def rotate():
    archives = sorted(BACKUP_DIR.glob('backup_*.tar.gz'))
    for old in archives[:-KEEP_LAST]:
        old.unlink()
        manifest_path(old).unlink(missing_ok=True)
        print(f'[ROTATE] Удалена копия {old.name}')
    print(f'Архивов осталось: {min(len(archives), KEEP_LAST)}')

def verify_restore(archive):
    manifest = json.loads(manifest_path(archive).read_text(encoding='utf-8'))
    if sha256(archive) != manifest['archive_sha256']:
        print('[FAIL] Архив повреждён')
        return False
    with TemporaryDirectory() as tmp:
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter='data')
        restored = make_manifest(Path(tmp) / SOURCE.name)
    expected = manifest['files']
    missing = expected.keys() - restored.keys()
    extra = restored.keys() - expected.keys()
    changed = [n for n in expected.keys() & restored.keys() if expected[n] != restored[n]]
    if not (missing or extra or changed):
        print(f'[OK] Восстановление проверено: {len(restored)} файлов')
        return True
    for label, names in [('Отсутствует', missing), ('Лишний', extra), ('Изменён', changed)]:
        for name in sorted(names):
            print(f'{label}: {name}')
    return False

def restore(archive):
    start = time.perf_counter()
    if not verify_restore(archive):
        return
    with TemporaryDirectory(dir='.') as tmp:
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter='data')
        recovered = Path(tmp) / SOURCE.name
        if SOURCE.exists():
            shutil.rmtree(SOURCE)
        shutil.move(str(recovered), str(SOURCE))
    print(f'[OK] Данные восстановлены за {time.perf_counter()-start:.4f} сек.')

def latest_backup():
    return sorted(BACKUP_DIR.glob('backup_*.tar.gz'))[-1]

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'backup'
    if mode == 'verify':
        verify_restore(latest_backup())
    elif mode == 'restore':
        restore(latest_backup())
    elif mode == 'backup':
        archive = create_backup()
        if verify_restore(archive):
            rotate()
