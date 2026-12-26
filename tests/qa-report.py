"""Generate redacted, repeatable QA notes. Never export logs or private filenames."""
import re, subprocess, sys
from pathlib import Path
run=subprocess.run(['bash','tests/android-regression.sh',*sys.argv[1:]],stdout=subprocess.PIPE,
                   stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
raw=run.stdout
def count(key):
    found=re.search(r'(?:^|[ℹ#] )'+key+r' (\d+)\s*$',raw,re.M)
    return found[1] if found else '—'
checks=[
 ('Компиляция Java и ресурсы AndroidX','PASS Media3 dependency and resource sentinels'),
 ('Сопоставление MP4 на JVM','PASS exact match'),
 ('Перенос JSON и управление очередью в Chromium','PASS offline: JSON transfer'),
 ('Фильтр журнала','PASS diagnostic redaction')]
report=['# Likerx · автоматическая проверка исходников','',
        'Сценарий '+('с приватной копией и SDK' if sys.argv[1:] else 'проверки ядра без SDK')+
        (' завершился с ошибкой.' if run.returncode else ' завершён.'),
        '',f"Node · пройдено {count('pass')}, ошибок {count('fail')}.",'']
for label,marker in checks:
    report.append('- '+label+' — '+('пройдено' if marker in raw else 'нет подтверждения'))
report+=['','Эта проверка не запускает установленную APK. Приёмка Android и выпуск отслеживаются [отдельно](https://github.com/Ytrella/Likerx/issues/1).']
body='\n'.join(report)+'\n'
print(body)
Path('docs/QA_STATUS.md').write_text(body)
if run.returncode:
    # First failing check only, no fixture or trace data.
    print('Failure code',run.returncode,'— run tests/android-regression.sh locally for details.',file=sys.stderr)
sys.exit(run.returncode)
