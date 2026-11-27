from pathlib import Path
import hashlib, json, os, platform, subprocess, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

# Official installer coordinates use Maven group:artifact:version[:classifier][@extension].
def art(coord):
    coord,_,ext=coord.partition('@')
    group,name,ver,*clas=coord.split(':')
    return '/'.join((group.replace('.','/'),name,ver,'-'.join([name,ver,*clas])+'.'+(ext or 'jar')))
def manifest(j):
    with zipfile.ZipFile(j) as z:
        v=z.read('META-INF/MANIFEST.MF').decode().replace('\r\n','\n').replace('\n ','')
    return dict(x.split(': ',1) for x in v.split('\n\n')[0].splitlines() if ': ' in x)
def fetch(url,path,h,algo='sha1'):
    def ok(p): return p.exists() and hashlib.new(algo,p.read_bytes()).hexdigest()==h
    if ok(path): return path
    from time import sleep
    path.parent.mkdir(parents=True,exist_ok=True)
    for i in range(4):
        try:
            with urllib.request.urlopen(url,timeout=50) as r:b=r.read()
            if hashlib.new(algo,b).hexdigest()!=h:raise ValueError('bad download checksum: '+url)
            path.write_bytes(b)
            return path
        except OSError:
            if i==3:raise
            sleep(1)
def prepare(d,installer,vm,java):
    d.mkdir(parents=True,exist_ok=True);mc=vm['id']
    libs=d/'libraries'
    with zipfile.ZipFile(installer) as z:
        ver,profile=[json.loads(z.read(p)) for p in ['version.json','install_profile.json']]
        assert ver['inheritsFrom']==mc and profile['minecraft']==mc
        (d/'client.lzma').write_bytes(z.read('data/client.lzma'))
    nf=ver['id'].removeprefix('neoforge-')
    def resolve(v):
        if v.startswith('['):
            return str(libs/art(v[1:-1]))
        if v=='/data/client.lzma': return str(d/'client.lzma')
        if v.startswith("'"):return v.strip("'")
        return v
    vars_={k:resolve(v['client']) for k,v in profile['data'].items()}
    cl=d/'versions'/mc/(mc+'.jar')
    vars_.update(ROOT=str(d),MINECRAFT_JAR=str(cl),SIDE='client',LIBRARY_DIR=str(libs))
    def expand(t):
        for k,v in vars_.items():t=t.replace('{'+k+'}',v)
        return resolve(t)
    all_art={x['downloads']['artifact']['path']:x['downloads']['artifact'] for x in [*profile['libraries'],*ver['libraries']]}
    gamelibs=[]
    host = {'linux': 'linux', 'win32': 'windows', 'darwin': 'osx'}.get(sys.platform, sys.platform)
    for x in vm['libraries']:
        f=x.get('downloads',{}).get('artifact')
        if not f:continue
        rules=x.get('rules',[])
        if rules:
            allowed=False
            for rule in rules:
                if rule.get('os',{}).get('name',host)==host: allowed=rule['action']=='allow'
            if not allowed: continue
        if 'natives-' in x['name']:
            cpu=platform.machine().lower()
            classifier=x['name'].rsplit(':',1)[-1]
            if ('arm64' in classifier)!=(cpu in ('arm64','aarch64')):continue
            if ('arm32' in classifier)!=(cpu.startswith('armv7')):continue
            if classifier.endswith('-x86')!=(cpu in ('i386','i686','x86')):continue
        all_art[f['path']]=f;gamelibs.append((x['name'],str(libs/f['path'])))
    def download(x):return fetch(x['url'],libs/x['path'],x['sha1'])
    with ThreadPoolExecutor(9) as ex:list(ex.map(download,all_art.values()))
    for a,out in [('client',cl),('client_mappings',Path(vars_['MOJMAPS']))]:
        f=vm['downloads'][a];fetch(f['url'],out,f['sha1'])
    pinned=hashlib.sha256(installer.read_bytes()).hexdigest()
    if not (d/'ok').exists() or (d/'ok').read_text()!=pinned or not Path(vars_['PATCHED']).is_file():
        for i,p in enumerate(profile['processors']):
            if 'client' not in p.get('sides',['client','server']):continue
            args=[expand(x) for x in p['args']]
            if args[:2]==['--task','DOWNLOAD_MOJMAPS']:continue
            jar=libs/art(p['jar']);cp=list(dict.fromkeys([jar,*[libs/art(c) for c in p['classpath']]]))
            param=[java,'-XX:ActiveProcessorCount=2','-Xmx900m','-cp',os.pathsep.join(map(str,cp)),manifest(jar)['Main-Class'],*args]
            with (d/f'proc-{i}.log').open('w') as log:subprocess.run(param,check=True,stdout=log,stderr=subprocess.STDOUT,cwd=d)
        assert Path(vars_['PATCHED']).is_file()
        (d/'ok').write_text(pinned)
    # Official installer writes the NeoForge universal library alongside the client.
    universal=libs/art('net.neoforged:neoforge:'+nf+':universal')
    if not universal.is_file():
        raise RuntimeError('Missing NeoForge universal in installer profile')
    patch=Path(vars_['PATCHED'])
    loaders={':'.join(x['name'].split(':')[:2]) for x in ver['libraries']}
    runtime=[str(libs/x['downloads']['artifact']['path']) for x in ver['libraries']]+[p for n,p in gamelibs if ':'.join(n.split(':')[:2]) not in loaders]
    return nf,patch,universal,runtime,ver
