import json
from backup import latest_backup, manifest_path, verify_restore

archive = latest_backup()
path = manifest_path(archive)
original = path.read_bytes()
manifest = json.loads(original)
keys = list(manifest['files'])
value = manifest['files'][keys[0]]
manifest['files'][keys[0]] = ('0' if value[0] != '0' else '1') + value[1:]
del manifest['files'][keys[1]]
try:
    path.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('Проверка изменённого манифеста:')
    verify_restore(archive)
finally:
    path.write_bytes(original)
original_archive = archive.read_bytes()
try:
    damaged = bytearray(original_archive)
    damaged[0] ^= 1
    archive.write_bytes(damaged)
    print('Проверка повреждённого архива:')
    verify_restore(archive)
finally:
    archive.write_bytes(original_archive)
print('Проверка после устранения повреждений:')
verify_restore(archive)
