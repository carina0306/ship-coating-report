"""Build a static Pages artifact. All source data are public. No visitor data is read."""
from hashlib import sha256
from pathlib import Path
import json
import shutil
import feeds

ROOT=Path(__file__).resolve().parents[1]
LIMIT=64
def require(ok,message):
    if not ok:raise ValueError(message)
def serialize(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf-8')
def seed():
    raw=(ROOT/'index.html').read_text(encoding='utf-8')
    doc=json.loads(raw.split('id="data" type="application/json">',1)[1].split('</script>',1)[0])
    require(len(doc['records'])>=81,'基础资料不完整')
    return doc

def checked(doc,base):
    require(doc['version']==1 and doc['seed']==base['revision'],'资料版本不兼容')
    require(isinstance(doc['records'],list) and len(doc['records'])==doc['count'],'历史资料数量异常')
    require(doc['digest']==sha256(serialize(doc['records'])).hexdigest(),'历史资料校验失败')
    ids={r['id'] for r in base['records']}
    for r in doc['records']:
        require(r['id'] not in ids and r.get('stream') in ('cross','ship'),'记录重复或分类错误')
        ids.add(r['id'])
        require(all(isinstance(r.get(k),str) and r[k] for k in ('id','title','date','source','type','url','stage','grade','addedAt')) and feeds.linkok(r['url']),'记录字段错误')
        require(all((isinstance(v,list) and all(isinstance(s,str) for s in v)) if k in ('tags','fields','analysis') else isinstance(v,str) for k,v in r.items()),'字段类型错误')
    return doc

def join(base,old,parts,now):
    if old:checked(old,base)
    previous=old or {}
    rows=list(previous.get('records',[]))
    known={k for r in base['records']+rows for k in feeds.keys(r)}
    ids={r['id'] for r in base['records']+rows}
    logs=[]; added=[];cross=0
    require(len(parts)>0,'未运行任何通道')
    for result,incoming in parts:
        log=dict(result,added=0);logs.append(log)
        if log['status']!='ok':continue
        for r in incoming:
            keys=feeds.keys(r)
            if r['id'] in ids or any(k in known for k in keys):continue
            ids.add(r['id']);known.update(keys);added.append(r['id'])
            rows.append(r);log['added']+=1
            cross+=int(r['stream']=='cross')
    success=sum(x['status']=='ok' for x in logs)
    status='ok' if success==len(logs) else 'partial' if success else 'failed'
    run=dict(time=now,trigger='cloud',status=status,ids=added,cross=cross,revised=[],sources=logs)
    doc=dict(version=1,seed=base['revision'],records=rows,count=len(rows),digest=sha256(serialize(rows)).hexdigest(),
             updatedAt=now if success else previous.get('updatedAt',base['updatedAt']),
             lastComplete=now if status=='ok' else previous.get('lastComplete',''),
             lastBatch=(dict(time=now,ids=added,cross=cross) if added else previous.get('lastBatch')),
             run=run)
    return checked(doc,base)

def publish(doc,out):
    out.mkdir(exist_ok=True,parents=True)
    for f in ['index.html','manifest.webmanifest','sw.js','.nojekyll']:
        shutil.copyfile(ROOT/f,out/f)
    shutil.copytree(ROOT/'icons',out/'icons',dirs_exist_ok=True)
    data=out/'data'; data.mkdir(exist_ok=True)
    parts=[]
    for start in range(0,len(doc['records']),LIMIT):
        section=doc['records'][start:start+LIMIT]
        payload=serialize(section);token=sha256(payload).hexdigest()
        (data/(token+'.json')).write_bytes(payload)
        parts.append([token,len(section)])
    manifest={k:v for k,v in doc.items() if k not in ['records','digest']}
    # Currently added IDs are already in run. Only transmit a separate list for zero-result days.
    if doc['run']['ids']:manifest.pop('lastBatch',None)
    manifest['parts']=parts
    (data/'latest.json').write_bytes(serialize(manifest))
    return manifest

def main():
    base=seed()
    path=ROOT/'data'/'state.json'
    previous=checked(json.loads(path.read_bytes()),base) if path.exists() else None
    doc=join(base,previous,feeds.gather(),feeds.stamp())
    publish(doc,ROOT/'_site')
    path.parent.mkdir(exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_bytes(serialize(doc));tmp.replace(path)
    log=doc['run']
    print('任务结果',log['status'], '累计新增',doc['count'],'本次新增',len(log['ids']),'其中跨行业',log['cross'])
    for item in log['sources']:
        print(item['name'],item['status'],item['checked'],item['matched'],item['added'],item.get('error',''))
    if log['status']=='failed':print('::warning::全部检索失败，保留原有资料，发布故障提示')
    if log['status']=='partial':print('::warning::部分通道失败，已保留其他通道的新资料')

if __name__=='__main__':main()
