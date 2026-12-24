"""Run from repository root with python -B -X utf8 scripts/g2_m1.py."""
import csv, json, hashlib, heapq, math, sys, tempfile
from pathlib import Path
from collections import Counter, defaultdict
from itertools import pairwise, product
import prepare_osm_survey as osm

if not __debug__:
    raise RuntimeError('Do not disable assertions')
D = Path('deliverables/G2/M1')
P = Path('data/processed')
F = Path('frozen/G1')
scratch = tempfile.TemporaryDirectory()
O = Path(scratch.name)
stats = {}
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def table(p):
    with Path(p).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def enc(x):
    return json.dumps(x, ensure_ascii=False) if isinstance(x,(dict,list)) else x

def write(name, rows, fields=None):
    keys = fields or list(dict.fromkeys(k for row in rows for k in row))
    with (O/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, keys, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:enc(v) for k,v in r.items()})

def check(rows):
    for r in rows:
        assert r['status']=='UNVERIFIED' and all(r[k] for k in
            ['evidence_ref','assumed_value','sensitivity_range','verification_plan'])

manifest = (F/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
entries = [line.split('  ', 1) for line in manifest]
assert len(entries) == len({path for _, path in entries}) == 151, 'G1 清单须包含 151 个唯一文件'
for label, root in [('work', Path('.')), ('archive', F)]:
    mismatches = []
    for expected_hash, path in entries:
        file_path = root / path
        if not file_path.is_file() or sha(file_path) != expected_hash:
            mismatches.append(path)
    stats[label + '_exceptions'] = mismatches
assert not (stats['work_exceptions'] or stats['archive_exceptions']), (
    f"G1 清单校验失败：work_exceptions={stats['work_exceptions']}, "
    f"archive_exceptions={stats['archive_exceptions']}"
)
stats['manifest_each']=len(entries)
cfg=read('config/config.yaml')
g=read(P/'graph.json')
assert sha('config/config.yaml')==g['config_sha256']=='c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3'
stats['config']=g['config_sha256']
stats['graph']=sha(P/'graph.json')
N={n['node_id']:n for n in g['nodes']}
E={e['edge_id']:e for e in g['edges']}
assert len(N)==len(g['nodes'])==154 and len(E)==len(g['edges'])==335
check(g['nodes']+g['edges'])
adj=defaultdict(list)
controlled=[]
for e in E.values():
    assert e['from'] in N and e['to'] in N and e['length']>0 and e['width']>0
    flow=cfg['flow_per_m_s'][e['type']]
    assert math.isclose(e['capacity'],flow*e['width'],abs_tol=1e-6)
    adj[e['from']].append((e['to'],e['length']))
    if e.get('width_controlled'):
        assert e['width']==5.1
        controlled.append(dict(e,coverage='情景适用，实体未知',pre_m=1.5,
            pre_people_s=round(flow*1.5,6),post_people_s=e['capacity'],
            assumed_value={'scenario_width_m':5.1,'actual_coverage':None},
            sensitivity_range={'width_m':[1.5,5.1],'coverage':[False,True]},
            verification_plan='索取2024竣工通道编号图，按段双端及瓶颈量净宽，扣栏杆障碍并拍照，两向共用记录',
            evidence_ref=e['evidence_ref']+';docs/evidence/README.md#A-WIDTH'))
assert len(controlled)==32 and set(Counter(e['segment_id'] for e in controlled).values())=={2}
write('5.1m适用',controlled)
write('未覆盖',[],list(controlled[0]))
stats['controlled_directed']=len(controlled)
Z=table(P/'zones.csv')
M=table('data/mapping/zones_mapping.csv')
zones={z['zone_id'] for z in Z}
gates={n for n in N if N[n]['is_exit']}
assert len(zones)==len(Z)==16 and len(gates)==4
assert len(M)==len({m['raw_id'] for m in M})==156
assert sum(int(z['pop']) for z in Z)==10000
for z in Z:
    z['mapping_sum']=sum(int(m['seats']) for m in M if m['zone_id']==z['zone_id'])
    assert int(z['pop'])==int(z['seats'])==z['mapping_sum']
    z['ticket_count']=None
write('票务分区',Z)
write('票务映射',[dict(m,actual_section_id=None) for m in M])
W=table(P/'gate_walktimes.csv')
assert len(W)==64 and {(w['zone_id'],w['gate_id']) for w in W}==set(product(zones,gates))
diff=[]
for w in W:
    a,b=w['zone_id'],w['gate_id']
    inp=json.loads(w['derivation_inputs'])
    assert inp['graph_sha256']==stats['graph'] and w['calculation_status']=='DERIVED'
    dist={a:0}
    q=[(0,a)]
    while q:
        d,u=heapq.heappop(q)
        if d!=dist[u]: continue
        for v,l in adj[u]:
            if d+l<dist.get(v,math.inf):
                dist[v]=d+l
                heapq.heappush(q,(d+l,v))
    u,total=a,0
    for i in inp['route_edge_ids']:
        assert E[i]['from']==u
        u=E[i]['to']
        total+=E[i]['length']
    assert u==b and abs(total-dist[b])<1e-6
    row=dict(zone_id=a,gate_id=b,status=w['status'],evidence_ref='data/processed/gate_walktimes.csv;'+stats['graph'])
    for k,x in [('distance_m',total),('walk_time_s',total/cfg['walking_speed_m_s']['v0'])]:
        assert abs(float(w[k])-x)<0.001,(a,b,k,x,w[k])
        row.update({'v1_'+k:w[k],'v2_'+k:w[k],'delta_'+k:0,'recomputed_'+k:round(x,6)})
    for k in ['assumed_value','sensitivity_range']:
        obj=json.loads(w[k])
        for field in ['stairs_up','stairs_down','stair_width_m','slope','distance_m']:
            obj.setdefault(field,None)
        w[k]=enc(obj)
    w['verification_plan']=f'现场组从{a}至{b}沿边序列复走，记录封控、测距、上下阶数、梯段最窄净宽、净高差与水平程、无拥堵秒表三次原值及照片'
    w['evidence_ref']+=';data/processed/graph.json'
    row.update({k:w[k] for k in ['assumed_value','sensitivity_range','verification_plan']})
    diff.append(row)
write('gate_walktimes_v2',W)
write('步行差值',diff)
stats['walk_status']=dict(Counter(w['status'] for w in W))
stats['measured_fraction']=sum(w['status']=='VERIFIED' for w in W)/64

source=Path('data/raw/C4_OpenStreetMap_20261213.osm')
assert sha(source)==osm.SNAPSHOT_SHA256
root=osm.ET.parse(source).getroot()
nodes={n.get('id'):n for n in root.findall('node')}
ways={w.get('id'):w for w in root.findall('way')}
def refs(way):
    return [n.get('ref') for n in way.findall('nd')]
ring=[osm.coordinates(nodes[i]) for i in refs(ways[osm.STADIUM_ID])[:-1]]
center=[sum(p[i] for p in ring)/len(ring) for i in range(2)]
eligible=[]
for way in ways.values():
    ids,t=refs(way),osm.tags(way)
    if osm.walk_class(t) and len(ids)>=2 and all(i in nodes for i in ids) and any(
            osm.distance_m(center,osm.coordinates(nodes[i]))<=1250 for i in ids):
        eligible.append((way,ids,t))
_,edges=osm.build_features(nodes,eligible)
B={r['edge_id']:r for f in edges if (r:=f['properties'])['osm_walk_class']=='B'}
samples=table('docs/evidence/C4/B类抽核清单.csv')
assert len(B)==438 and len({s['edge_id'] for s in samples})==len(samples)==134
audit=[]
for s in samples:
    r=B[s['edge_id']]
    way=ways[s['osm_way_id']]
    ids=refs(way)
    t=osm.tags(way)
    seq=r['derivation_inputs']['osm_node_ids']
    assert t['highway']==r['osm_highway']==s['highway']
    assert any(ids[j:j+len(seq)] in [seq,seq[::-1]] for j in range(len(ids)))
    pts=[tuple(map(math.radians,osm.coordinates(nodes[i]))) for i in seq]
    length=sum(math.hypot((x2-x)*math.cos((y+y2)/2),y2-y)*6371008.8
               for (x,y),(x2,y2) in pairwise(pts))
    links=[e['edge_id'] for e in E.values() if e.get('osm_highway') and
           e['derivation_inputs']['osm_way_id']==s['osm_way_id'] and
           set(pairwise(seq)) & set(pairwise(e['derivation_inputs']['osm_node_ids']))]
    audit.append(dict(s,**{k:v for k,v in r.items() if k!='edge_id'},graph_edges=links,
        osm_tags=t,local_length_m=round(length,6),desk_delta_m=round(length-r['length'],6),
        field_width_error_m=None,field_slope_error=None,field_length_error_m=None,
        calculation_status='DERIVED'))
write('B抽核',audit)
for key,group in [('population',B.values()),('sample',audit)]:
    stats[key]=dict(Counter(r['osm_highway'] for r in group))
stats['max_abs_desk_delta_m']=max(abs(r['desk_delta_m']) for r in audit)
stats['B_with_graph_overlap']=sum(bool(r['graph_edges']) for r in audit)
geo=[]
for i,n in N.items():
    if n['type'] in ('road','sink'): continue
    old=dict(x=n['x'],y=n['y'],level=n['level'],elevation_m=n['assumed_value'].get('elevation_m'),
             angle_deg=n.get('derivation_inputs',{}).get('angle_deg'))
    geo.append(dict(n,old=old,new=old,changed=False,
        verification_plan='场馆工程部提供带轴网、北箭头及控制点的首层和相邻层竣工图、剖面，活动安保核门表，南广场面北拍双门号并测门槛高程'))
write('几何差值',geo)
inc=[]
for scene in ['S2','S3']:
    path=f'config/scenarios/{scene}.yaml'
    v=read(path)['incident']
    n=N[v['center_node_id']]
    assert n['type']==v['center_node_type']
    v['verification_plan']+=' 场馆安保与活动方标注布场图，L0 签认坐标及情景。'
    v['evidence_ref']+=';'+path+';data/processed/graph.json'
    inc.append(dict(v,scenario=scene,proxy_xy=n['coordinates']))
write('事故',inc)
S=table(P/'sinks.csv')
assert {s['type'] for s in S}=={'metro','bus','taxi','lodging','walk_home'} and len(S)==5
for s in S:
    assert N[s['sink_id']]['coordinates']==[float(s['x']),float(s['y'])]
    if s['headway']:
        assert abs(float(s['batch_size'])/float(s['headway'])-float(s['service_rate']))<1e-7
    if s['type'] in ['metro','bus']:
        s['evidence_ref']+=';docs/evidence/C4/C4_运营班次取证_20261220.md'
        s['verification_plan']+=' 索取目标日分方向到发时刻、末班、加班车与剩余载量，逐班对表。'
    s['target_day_schedule']=None
write('汇点',S)
G=table(P/'guide_points.csv')
write('引导',G)
tasks=[]
for key,rows,ids in [('01',audit,'edge_id'),('02',W,'zone_id gate_id'),('03',inc[:1],'scenario'),
        ('04',inc[1:],'scenario'),('05',geo,'node_id'),('06',controlled,'edge_id'),
        ('12',Z,'zone_id'),('13',M,'raw_id'),('14',G,'point_id')]+[
        (f'{i:02}',[next(s for s in S if s['type']==t)],'sink_id')
        for i,t in enumerate(['metro','bus','taxi','lodging','walk_home'],7)]:
    check(rows)
    for r in rows:
        tasks.append(dict(cr='CR-G2-DATA-'+key,id='/'.join(r[k] for k in ids.split()),
            **{k:r[k] for k in ['status','assumed_value','sensitivity_range','verification_plan','evidence_ref']},
            measured_value_unit=None,measured_minus_model=None,time=None,observer=None,attachment=None,reviewer=None))
write('待人工实测表',tasks)
stats['tasks']=len(tasks)
for k in ['nodes','edges']:
    src=read(P/(k+'.geojson'))['features']
    index=N if k=='nodes' else E
    assert len(src)==len(index)
    for feature in src:
        r=feature['properties']
        item=index[r[k[:-1]+'_id']]
        assert item['coordinates']==feature['geometry']['coordinates']
        if k=='edges':
            assert all(item[f]==r[f] for f in ['from','to','type','width','length','segment_id'])
for variant,width in cfg['stand_passage_width_m']['variants'].items():
    values=[width*cfg['flow_per_m_s'][r['type']] for r in controlled]
    stats[variant]=[width,len(values),round(min(values),6),round(max(values),6)]
assert len({r['segment_id'] for r in audit})==67
assert all(stats['sample'][k]>=math.ceil(v*.3) for k,v in stats['population'].items())
assert len(table(next(Path('data/raw/C1').glob('*.csv'))))==77
assert len(G)==20
stats['geometry_rows']=len(geo)
stats['zones_population']=[len(Z),sum(int(z['pop']) for z in Z)]
stats['graph_counts']=[len(N),len(E)]
stats['max_walk_residual']={k:max(abs(float(row['v1_'+k])-row['recomputed_'+k]) for row in diff)
    for k in ['distance_m','walk_time_s']}
sys.path.insert(0,str(Path.cwd()))
from sim.runner import load_graph
try:
    load_graph(P/'graph.json')
except ValueError as err:
    stats['M2_loader']=str(err)
else:
    stats['M2_loader']='读取成功，尚未跑内核'
stats['csv_sha256']={p.name:sha(p) for p in sorted(O.glob('*.csv'))}
for p in [D/'IC-GRAPH-01_v1.0.md',Path('docs/DATA_DICTIONARY_v1.1.md')]:
    if p.exists(): stats[p.name]=sha(p)
(O/'自查.json').write_bytes((json.dumps(stats,ensure_ascii=False,indent=2)+'\n').encode())
out=D/'v2'
out.mkdir(exist_ok=True)
for p in O.iterdir():
    dest=out/p.name
    if dest.exists() and sha(dest)!=sha(p):
        raise ValueError(f'{dest} 已存在且不同，保留旧版并新建版本')
for p in O.iterdir():
    dest=out/p.name
    if not dest.exists(): dest.write_bytes(p.read_bytes())
scratch.cleanup()
assert table(out/'gate_walktimes_v2.csv')==W
print((out/'自查.json').read_text(encoding='utf8'))
print(f"G1 冻结清单：工作树 {len(entries)}/151，归档 {len(entries)}/151。")
if '合成图' in stats['M2_loader']:
    print('真实图尚未接入，不能签发 E1/E2。')
