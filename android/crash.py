"""Read an existing Android crash buffer. No app launch, reset, file writes or raw messages."""
import os,re,subprocess,sys
PACKAGES=('app.likerx.local','app.likerx.review')
def extract(lines):
    current=None
    for row in lines:
        line=row.strip()
        if 'FATAL EXCEPTION:' in line or line.startswith('*** ***'):
            current=None
        if line.startswith('Process: '):
            current=line.split(',')[0][9:]
            if current in PACKAGES:
                yield 'Process '+current
            continue
        if current not in PACKAGES:
            continue
        # Do not export exception messages, paths, URIs, identifiers or thread names.
        match=re.fullmatch(r'(?:(Caused by: |Suppressed: ))?([a-zA-Z_$][\w$.]*(?:Exception|Error|Throwable))(?::.*)?',line)
        if match:
            yield (match[1] or '')+match[2]
            continue
        frame=re.fullmatch(r'at ((?:app\.likerx\.|androidx\.|android\.|java\.|com\.google\.|org\.vosk\.)[\w$.<>]+)\((?:[\w$.]+(?::(\d+))?|Native Method|Unknown Source)\)',line)
        if frame:
            yield frame[1]+(':'+frame[2] if frame[2] else '')
if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1]=='--stdin':
        data=sys.stdin
    else:
        try:
            proc=subprocess.run([os.environ.get('ADB','adb'),'logcat','-b','crash','-d','-v','raw','AndroidRuntime:E','*:S'],timeout=15,capture_output=True,text=True,errors='replace')
        except (OSError,subprocess.TimeoutExpired):
            sys.exit("ADB missing or timed out")
        if proc.returncode:
            sys.exit('ADB unavailable. Check attached device and USB debugging authorization.')
        data=proc.stdout.splitlines()
    result=list(extract(data))
    if not result:
        sys.exit('No matching Java crash. Native crashes and OS process exits require separate evidence.')
    print(*result,sep='\n')
