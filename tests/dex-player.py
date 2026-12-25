import sys,zipfile,struct
for apk in sys.argv[1:]:
 d=zipfile.ZipFile(apk).read('classes.dex')
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def name(i):
  s=word(word(60)+4*word(word(68)+4*i))
  while d[s]&128:s+=1
  return d[s+1:d.index(b'\0',s)]
 wanted=b'Landroidx/collection/CircularIntArray;'
 if not any(name(word(word(100)+i*32))==wanted for i in range(word(96))):
  sys.exit("Missing Media3 async decoder dependency CircularIntArray in "+apk)
 print("PASS Media3 CircularIntArray defined in classes.dex")
