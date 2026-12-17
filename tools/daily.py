"""Make N new QUIET REPS videos and schedule them in Buffer.
usage: python3 daily.py DATE 'tiktok=15:00:1,18:00:2,21:00:3;youtube=15:00:1,21:00:3;instagram=18:00:2'
Buffer key: env BUFFER_KEY or ~/.secrets/buffer_qr. Run from repo root."""
import json,sys,os,subprocess,datetime,zoneinfo
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(REPO)
DATE=sys.argv[1]; PLAN=sys.argv[2]
KEY=os.environ.get('BUFFER_KEY') or open(os.path.expanduser('~/.secrets/buffer_qr')).read().strip()
CH={'tiktok':'6b0e10728541f09ecbfff2fc','instagram':'6b0e0d7c8541f09ecbff923d','youtube':'6b0e0d038541f09ecbff8eab'}
RAW='https://raw.githubusercontent.com/ym4nkf68ny-wq/quiet-reps-media/main/'
bank=json.load(open('content/bank.json')); st=json.load(open('content/state.json'))
slots={}
for part in PLAN.split(';'):
    net,s=part.split('='); slots[net]=[(x.split(':')[0]+':'+x.split(':')[1],int(x.split(':')[2])) for x in s.split(',')]
need=max(n for v in slots.values() for _,n in v)
fresh=[b for b in bank if b['id'] not in st['used']]
order=os.environ.get('ORDER','story,product,story').split(',')
pick=[]
for typ in order[:need]:
    pool=[b for b in fresh if b.get('type','product')==typ and b not in pick] or [b for b in bank if b.get('type','product')==typ and b not in pick]
    pick.append(pool[0])
CTAS=[("TRAIN ALONE? COMMENT ME","Train alone? Comment ME. Let's see how many of us there are 🤫"),
 ("SHOWED UP TODAY? COMMENT YES","Showed up today? Comment YES. No excuses in the comments."),
 ("RATE YOUR DAY 1-10 IN COMMENTS","Rate your discipline today 1–10. Be honest 👇"),
 ("WHAT TIME DID YOU TRAIN?","What time did you train today? Early birds vs night grinders 👇"),
 ("TODAY IN ONE WORD. GO.","Describe today in ONE word 👇"),
 ("TAG SOMEONE WHO NEEDS THIS","Tag someone who works in silence 👇"),
 ("REST DAY OR NO DAYS OFF?","Rest day or no days off? Defend your answer 👇"),
 ("WRITE 'DONE' WHEN YOU'RE DONE","Write DONE when today's reps are finished. I'll check 👇")]
import hashlib
def cta_for(i): return CTAS[int(hashlib.md5(i.encode()).hexdigest(),16)%len(CTAS)]
files={}
for i,b in enumerate(pick,1):
    out=f"videos/{DATE}{os.environ.get('SUF','')}_{b['id']}.mp4"
    spec=dict(b); spec['seed']=i+len(st['used'])
    spec['cta']=os.environ.get('CTA') or cta_for(b['id'])[0]
    if b.get('type')=='day':
        n=(datetime.date.fromisoformat(DATE)-datetime.date(2026,12,31)).days; spec['day']=n
        spec['hook']=[f"DAY {n}/365"]; spec['line']=f"Day {n}/365. {b['line']}"; b=spec; pick[i-1]=b
    json.dump(spec,open('/tmp/spec.json','w'))
    subprocess.run(['python3','tools/make_video.py','/tmp/spec.json',out],check=True); files[i]=(out,b)
for b in pick: st['used'].append(b['id'])
json.dump(st,open('content/state.json','w'),indent=1)
g=['git','-c','user.name=QUIET REPS','-c','user.email=andriy576710@gmail.com']
subprocess.run(['git','add','videos','content'],check=True)
subprocess.run(g+['commit','-qm',f'Videos {DATE}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'],check=True)
subprocess.run(['git','-c','push.negotiate=true','push','-q'],check=True)
import time
for _ in range(20):
    ok=all(subprocess.run(['curl','-s','-o','/dev/null','-w','%{http_code}',RAW+f],capture_output=True,text=True).stdout=='200' for f,_ in files.values())
    if ok: break
    time.sleep(6)
Q="mutation($i:CreatePostInput!){ createPost(input:$i){ __typename ... on PostActionSuccess{ post{ id status dueAt } } ... on InvalidInputError{message} ... on LimitReachedError{message} ... on UnexpectedError{message} ... on RestProxyError{message} } }"
tz=zoneinfo.ZoneInfo('Europe/Madrid'); res=[]
for net,lst in slots.items():
    for hm,n in lst:
        f,b=files[n]
        due=datetime.datetime.fromisoformat(f"{DATE}T{hm}:00").replace(tzinfo=tz).isoformat()
        cap=f"{b['line']} 🤫\n\n{os.environ.get('CAPCTA') or cta_for(b['id'].split('/')[0])[1]}\n\nQUIET REPS — clothing for the work nobody sees.\nFirst 50 orders: -15% with code FIRSTREP (link in bio).\n\n#quietreps #discipline #gymmotivation #selfimprovement #grindinsilence"
        meta={'tiktok':{"tiktok":{"title":b['line'][:90]}},'instagram':{"instagram":{"type":"reel","shouldShareToFeed":True}},
              'youtube':{"youtube":{"type":"short","title":(b['line']+' #shorts')[:95],"categoryId":"22","privacy":"public","madeForKids":False}}}[net]
        inp={"channelId":CH[net],"text":cap,"assets":[{"video":{"url":RAW+f,"metadata":{"thumbnailOffset":300}}}],"metadata":meta,
             "mode":"customScheduled","dueAt":due,"schedulingType":"automatic","needsApproval":False}
        r=subprocess.run(['curl','-s','--max-time','60','https://api.buffer.com','-H','Content-Type: application/json','-H',f'Authorization: Bearer {KEY}','-d',json.dumps({"query":Q,"variables":{"i":inp}})],capture_output=True,text=True)
        d=json.loads(r.stdout)['data']['createPost']; res.append((net,hm,b['id'],d['__typename'],d.get('message')))
for x in res: print(*x)
