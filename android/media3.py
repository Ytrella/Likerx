import os
os.makedirs("media",exist_ok=True)
import concurrent.futures,subprocess,pathlib,zipfile
def fetch(spec):
 name=spec.split('/')[-1]
 jar=pathlib.Path('media/'+name+'.jar')
 if jar.exists():return
 aar=not spec.endswith('.jar')
 url=('https://dl.google.com/dl/android/maven2/'+spec+('.aar' if aar else '') if spec.startswith('androidx/') else 'https://repo.maven.apache.org/maven2/'+spec)
 path='media/'+name+('.aar' if aar else '.jar')
 subprocess.run(['curl','-fsSL','--retry','2','--max-time','45',url,'-o',path],check=True)
 if aar:jar.write_bytes(zipfile.ZipFile(path).read('classes.jar'))
items=['androidx/collection/collection/1.2.0/collection-1.2.0.jar']+['androidx/media3/media3-'+m+'/1.5.1/media3-'+m+'-1.5.1' for m in 'exoplayer common container datasource decoder extractor database'.split()]+['androidx/core/core/1.8.0/core-1.8.0','androidx/exifinterface/exifinterface/1.3.6/exifinterface-1.3.6','com/google/guava/guava/33.3.1-android/guava-33.3.1-android.jar','com/google/guava/failureaccess/1.0.2/failureaccess-1.0.2.jar']
with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(fetch,items))
