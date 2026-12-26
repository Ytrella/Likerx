"""Test the redaction boundary only. This is not a device crash report."""
import subprocess,sys
def check(text):
 return subprocess.run([sys.executable,'android/crash.py','--stdin'],input=text,text=True,capture_output=True)
r=check("""FATAL EXCEPTION: unrelated
Process: unrelated, PID: 70
java.lang.Error: discard
FATAL EXCEPTION: main
Process: app.likerx.review, PID: 71
java.lang.IllegalStateException: content://private/file.mp4
    at app.likerx.local.Publication.play(Publication.java:81)
Caused by: java.io.IOException: private
FATAL EXCEPTION: other
Process: unrelated, PID: 72
java.lang.Error: discard""")
assert r.returncode==0
assert r.stdout.splitlines()==['Process app.likerx.review','java.lang.IllegalStateException','app.likerx.local.Publication.play:81','Caused by: java.io.IOException']
assert check('').returncode!=0
print('PASS diagnostic redaction')
