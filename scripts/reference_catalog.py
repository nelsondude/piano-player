"""Resolve screenshot references to exact recording metadata; no automatic cover selection."""
import json,time,urllib.parse,urllib.request
from pathlib import Path
TRACKS=[('una-mattina','Ludovico Einaudi Una Mattina'),('icarus','Tony Ann ICARUS'),('breathtaker','SYML Breathtaker'),('autumn-days','Morunas Autumn Days'),('space','French Fuse Space'),('divenire','Ludovico Einaudi Divenire'),('no6-sol','Andreas Hauschild No6 Sol'),('idea-15','Gibran Alcocer Idea 15'),('arrival','The Cinematic Orchestra Arrival of the Birds'),('butterflies','Tony Anderson Butterflies Piano Sonata'),('experience','Ludovico Einaudi Experience'),('melting','Evgeny Grinko Melting'),('fireflies','Stephan Moccio Fireflies'),('breathing','Jamie Duffy Breathing')]
root=Path('.local/reference-audio'); root.mkdir(parents=True,exist_ok=True)
for slug,term in TRACKS:
 path=root/f'{slug}.catalog.json'
 if path.exists(): data=json.loads(path.read_text())
 else:
  url='https://itunes.apple.com/search?'+urllib.parse.urlencode(dict(term=term,entity='song',limit=12,country='US'))
  try:
   with urllib.request.urlopen(url,timeout=20) as f: data=json.load(f)
   path.write_text(json.dumps(data,indent=2))
  except Exception as exc:
   print(slug,'ERROR',str(exc),flush=True);continue
  time.sleep(3.1)
 print(slug,flush=True)
 for x in data.get('results',[]):
  print({k:x.get(k) for k in ('trackId','trackName','artistName','collectionName','trackTimeMillis')},flush=True)
