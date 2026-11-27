import json, os, shutil, subprocess, zipfile
from pathlib import Path
import tempfile
def launch(d,mod,vm,profile,rt,java_home,probe_src):
    j=java_home/'bin';exe='.exe' if os.name=='nt' else ''
    nf=profile['id'].removeprefix('neoforge-'); game=vm['id']
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        run=Path(tmp);mods=run/'mods';mods.mkdir()
        classes=run/'classes';classes.mkdir()
        subprocess.run([j/('javac'+exe),'--release','21','-Xlint:deprecation,removal','-Werror','-proc:none','-cp',os.pathsep.join(rt),'-d',classes,probe_src],check=True)
        with zipfile.ZipFile(mods/'sgprobe.jar','w') as z:
            for f in classes.rglob('*.class'):z.write(f,f.relative_to(classes))
            z.writestr('META-INF/neoforge.mods.toml','modLoader="lowcodefml"\nloaderVersion="[1,)"\nlicense="ARR"\n[[mods]]\nmodId="sgprobe"\nversion="1.0"\n[[mixins]]\nconfig="sgprobe.mixins.json"\n')
            z.writestr('sgprobe.mixins.json',json.dumps({'required':True,'minVersion':'0.8','compatibilityLevel':'JAVA_21','package':'testonly.sgprobe','client':['NativeProbe']}))
        if mod:shutil.copyfile(mod,mods/mod.name)
        (run/'config').mkdir()
        (run/'config/fml.toml').write_text('earlyWindowControl=false\nearlyWindowProvider="none"\n')
        rep={'library_directory':str(d/'libraries'),'classpath_separator':os.pathsep,'version_name':profile['id']}
        def exp(s):
            for k,v in rep.items():s=s.replace('${'+k+'}',v)
            return s
        cp=rt+[str(d/'versions'/game/(game+'.jar'))]
        opts=[j/('java'+exe),'-XX:ActiveProcessorCount=2','-Xmx650m',*(exp(x) for x in profile['arguments']['jvm'])]
        opts+=['-cp',os.pathsep.join(cp),profile['mainClass'],*profile['arguments']['game'],'--gameDir',str(run),'--assetsDir',str(run),'--accessToken','0','--version',profile['id'],'--assetIndex',vm['assetIndex']['id'],'--username','Player','--uuid','00000000000000000000000000000000','--userType','legacy','--versionType','release']
        result=subprocess.run(opts,cwd=run,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150)
        s=result.stdout.decode(errors='replace')
        (d/'launch.log').write_text(s)
        if result.returncode or 'SIGNGUARD_NEOFORGE_PROBE_OK' not in s:
            raise RuntimeError('No native loader transform marker; exit '+str(result.returncode)+':\n'+s[-7000:])
        print('PASS: native NeoForge client discovers loads and transforms the sign editor:',nf)
