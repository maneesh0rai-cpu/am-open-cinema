import workflow
import os,sys,json,subprocess as sp,shutil,threading,webbrowser,uuid,zipfile,time,re
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,unquote
import xml.etree.ElementTree as ET
ROOT=Path(os.environ.get('AM_HOME',Path.home()/'Movies'/'Open Cinema')).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
UI=Path(__file__).with_name('studio.html')
lock=threading.Lock()
def uid():return uuid.uuid4().hex[:12]
def run(*a):
 p=sp.run(list(map(str,a)),stdout=sp.PIPE,stderr=sp.PIPE)
 if p.returncode:raise ValueError(p.stderr.decode(errors='replace')[-500:])
 return p.stdout
def ff(*a):return run('ffmpeg','-nostdin','-v','error','-y',*a)
def save(s):
 f=ROOT/'temp.json'
 f.write_text(json.dumps(s,ensure_ascii=False),encoding='utf8')
 f.replace(ROOT/'episodes.json')
def load():return json.loads((ROOT/'episodes.json').read_text('utf8'))
def media(name):
 if not re.fullmatch(r'[a-zA-Z0-9_.-]+',name) or name in ['.','..']:raise ValueError('Invalid file')
 return ROOT/name
def probe(p):
 data=json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',p))
 v=next((x for x in data['streams'] if x['codec_type']=='video'),None)
 if not v:raise ValueError('No video track')
 return dict(file=p.name,frames=round(float(v.get('duration') or data['format']['duration'])*25),size=f"{v['width']} × {v['height']}",audio=any(x['codec_type']=='audio' for x in data['streams']))
def build(e):
 # All edit decisions are in 25 fps frames. Out points are exclusive.
 pieces=[];cursor=0;last=0
 for c in e['clips']:
  if c['frames']<1:raise ValueError('Empty source')
  pieces.append((cursor,c['frames'],c,0));cursor+=c['frames']
 for fix in sorted(e['fixes'],key=lambda x:x['a']):
  a,b,k=fix['a'],fix['b'],fix['trim'];c=fix['clip']
  if not 0<=a<b<=cursor or k<0 or k+b-a>c['frames']:raise ValueError('Check repair range and replacement duration')
  if not fix['approved']:continue
  if a<last:raise ValueError('Overlapping approvals')
  last=b
  out=[]
  for i,n,m,t in pieces:
   j=i+n
   if j<=a or i>=b:out.append((i,n,m,t));continue
   if i<a:out.append((i,a-i,m,t))
   if j>b:out.append((b,j-b,m,t+b-i))
  pieces=sorted(out+[(a,b-a,c,k)])
 return pieces
def normalize(c,w,h):
 src=media(c['file']);p=ROOT/(src.stem+f'-{w}x{h}.mp4')
 if p.exists():return p
 dur=c['frames']/25
 args=[] if c['audio'] else ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
 tmp=p.with_suffix('.temp.mp4')
 ff('-i',src,*args,'-map','0:v:0','-map','0:a:0' if c['audio'] else '1:a:0','-vf',f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25,tpad=stop_mode=clone:stop_duration=1','-af','aresample=48000,apad','-ac',2,'-t',dur,'-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','17','-c:a','aac','-movflags','+faststart',tmp)
 tmp.replace(p);return p
def export(e):
 parts=build(e)
 if not parts:raise ValueError('Import footage first')
 w,h=map(int,e['format'].split('x'))
 if (w,h) not in [(720,1280),(1280,720),(1080,1920),(1920,1080)]:raise ValueError('Invalid resolution')
 base='Cut-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uid()[:4]
 root=ET.Element('fcpxml',version='1.10');el=ET.SubElement
 res=el(root,'resources');el(res,'format',id='r1',name=f'FFVideoFormat{h}p25' if w>h else 'FFVideoFormatRateUndefined',frameDuration='1/25s',width=str(w),height=str(h),colorSpace='1-1-1 (Rec. 709)')
 if w<h:res[0].attrib.pop('name')
 project=el(el(el(root,'library'),'event',name='A&M Open Cinema'),'project',name=e['name']+' '+base)
 total=sum(x[1] for x in parts)
 sec=lambda n:f'{n}/25s'
 seq=el(project,'sequence',format='r1',duration=sec(total),tcStart='0s',tcFormat='NDF',audioLayout='stereo',audioRate='48k')
 spine=el(seq,'spine');args=[];filters=[];refs={}
 for j,(i,n,c,t) in enumerate(parts):
  p=normalize(c,w,h)
  if p not in refs:
   ref=refs[p]='r'+str(len(refs)+2)
   asset=el(res,'asset',id=ref,name=c['name'],start='0s',duration=sec(c['frames']),hasVideo='1',hasAudio='1',audioSources='1',audioChannels='2',audioRate='48000',format='r1')
   el(asset,'media-rep',kind='original-media',src=p.as_uri())
  el(spine,'asset-clip',name=c['name'],ref=refs[p],offset=sec(i),start=sec(t),duration=sec(n),format='r1')
  args+=['-ss',t/25,'-t',n/25,'-i',p]
  filters.extend([f'[{j}:v]trim=end_frame={n},setpts=PTS-STARTPTS[v{j}]',f'[{j}:a]atrim=end_sample={n*1920},asetpts=PTS-STARTPTS[a{j}]'])
 filters.append(''.join(f'[v{j}][a{j}]' for j in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=1[v][a]')
 ff(*args,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-r','25','-fps_mode','cfr','-c:v','libx264','-preset','veryfast','-crf','18','-c:a','aac','-movflags','+faststart',media(base+'.mp4'))
 if probe(media(base+'.mp4'))['frames']!=total:raise ValueError('Duration mismatch. Review media.')
 media(base+'.fcpxml').write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root,encoding='utf-8'))
 return base
def demo():
 clips=[]
 for j,color in enumerate(['244360','315551','553858','825326']):
  p=ROOT/f'demo{j}.mp4'
  if not p.exists():ff('-f','lavfi','-i',f'color=c=0x{color}:s=270x480:r=25:d={10 if j==3 else 30}','-vf',f"drawgrid=w=45:h=48:t=1:c=white@0.12,drawbox=x=55:y={100+j*55}:w=160:h=110:t=3:c=white,drawbox=x=85:y={130+j*55}:w=100:h=50:t=fill:c=white@0.5",'-c:v','libx264','-threads',2,p)
  clips.append(dict(probe(p),name=['Arrival','Conversation','Departure','Alternate take'][j]))
 return dict(id=uid(),name='Demo · Episode 01',format='720x1280',mode='B',script='Arrival at the station.\n\nTwo friends meet under the clock.\n\nThey leave together.',refs=[],clips=clips[:3],fixes=[dict(a=1000,b=1200,trim=25,clip=clips[3],approved=False,reason='Practice replacing the middle eight seconds.')],before='Both friends stand under the clock.',after='They turn toward the exit.',issue='Match the eyeline during the conversation.',a=40,b=48,trim=1)
class Handler(BaseHTTPRequestHandler):
 def reply(self,x,typ='application/json',status=200):
  if not isinstance(x,bytes):x=json.dumps(x).encode()
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(x)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(x)
 def valid(self):
  return self.headers.get('Host')==addr and self.headers.get('Origin','http://'+addr)=='http://'+addr
 def do_GET(self):
  if not self.valid():return self.send_error(403)
  path=urlsplit(self.path).path
  if path=='/':return self.reply(UI.read_bytes(),'text/html; charset=utf-8')
  if path=='/state':return self.reply(load())
  if not path.startswith('/m/'):return self.send_error(404)
  p=media(path[3:])
  if not p.is_file():return self.send_error(404)
  size=p.stat().st_size;start=0;end=size-1
  match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
  if match:
   start=int(match[1]);end=min(end,int(match[2] or end))
   if start>end:return self.send_error(416)
  self.send_response(206 if match else 200)
  if match:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(end-start+1))
  self.send_header('Content-Type',{'.mp4':'video/mp4','.mov':'video/quicktime','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.wav':'audio/wav','.mp3':'audio/mpeg'}.get(p.suffix,'application/octet-stream'));self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
  with p.open('rb') as f:
   f.seek(start)
   while start<=end:
    buf=f.read(min(1024*256,end-start+1))
    if not buf:break
    try:self.wfile.write(buf)
    except (ConnectionError,BrokenPipeError):break
    start+=len(buf)
 def do_POST(self):
  if not self.valid() or self.headers.get('X-Studio')!='1':return self.send_error(403)
  try:
   n=int(self.headers['Content-Length'])
   if self.path.startswith('/upload/'):
    name=unquote(self.path[8:]).split('/')[-1];ext=Path(name).suffix.lower()
    if ext not in '.mp4 .mov .m4v .jpg .jpeg .png .webp .mp3 .wav .m4a .txt .docx'.split():raise ValueError('Unsupported format')
    p=ROOT/(uid()+ext)
    with p.open('wb') as f:
     while n:
      buf=self.rfile.read(min(n,1048576))
      if not buf:raise ValueError('Interrupted upload')
      f.write(buf);n-=len(buf)
    if ext=='.docx':
     with zipfile.ZipFile(p) as z:
      if z.getinfo('word/document.xml').file_size>8000000:raise ValueError('Document too large')
      doc=ET.fromstring(z.read('word/document.xml'))
      return self.reply(dict(text='\n'.join(''.join(t.text or '' for t in para.findall('.//{*}t')) for para in doc.findall('.//{*}p'))))
    if ext=='.txt':return self.reply(dict(text=p.read_text('utf-8-sig')))
    return self.reply(dict(probe(p) if ext in ['.mp4','.mov','.m4v'] else dict(file=p.name),name=name))
   data=json.loads(self.rfile.read(n))
   if self.path=="/scan":return self.reply(workflow.inspect_clip(media(data["file"])))
   if self.path=="/generate":
    p=media(uid()+".mp4")
    workflow.generate(data,p)
    return self.reply(dict(probe(p),name="Provider take"))
   with lock:
    if self.path=='/save':save(data);return self.reply(True)
    if self.path=='/joins':
     e=data['episode'];fix=e['fixes'][data['index']];a,b=fix['a'],fix['b']
     parts=build(e);images=[]
     for n in [a-1,a,b-1,b]:
      if n in (a,b-1):c,t=fix['clip'],fix['trim']+n-a
      else:
       part=next((x for x in parts if x[0]<=n<x[0]+x[1]),None)
       if part is None:images.append(None);continue
       i,_,c,t=part;t+=n-i
      p=media(c['file']);dst=media(p.stem+'-f'+str(t)+'.png')
      if not dst.exists():ff('-i',p,'-vf',f'fps=25,select=eq(n\\,{t})','-frames:v',1,dst)
      if not dst.exists():raise ValueError('Frame unavailable')
      images.append(dst.name)
     return self.reply(images)
    if self.path=='/export':return self.reply(export(data))
    if self.path=='/demo':return self.reply(demo())
    if self.path=='/reveal':run('open' if sys.platform=='darwin' else 'xdg-open',ROOT);return self.reply(True)
    raise ValueError('Unknown request')
  except Exception as ex:self.reply(dict(error=str(ex)),status=400)
if __name__=='__main__':
 if not (ROOT/'episodes.json').exists():save([demo()])
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 addr='127.0.0.1:'+str(server.server_port)
 print('http://'+addr,flush=True)
 if not os.environ.get('AM_HOME'):webbrowser.open('http://'+addr)
 server.serve_forever()
