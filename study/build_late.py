"""Build a separate development executable with the pinned simulator's flags."""
from pathlib import Path
import subprocess, shlex, hashlib
root=Path.cwd()
old=Path(Path('.work/simulator-path').read_text().strip())
build=old.parents[2]/'cmake-study'
out=build/'fair-cascade'
out.mkdir(exist_ok=True)
binary=out/'fair-cascade'
src=root/'study/disaster-study.cc'
cmds=subprocess.check_output(['ninja','-t','commands','scratch_cellular-disaster-study'],cwd=build,text=True)
cc,ld=[shlex.split(line) for line in cmds.splitlines() if 'cellular-disaster-study' in line]
link=ld[2:ld.index('&&',2)]
assert link[link.index('-o')+1]==str(old)
link[link.index('-o')-1:link.index('-o')+2]=['cascade.o','-o',str(binary)]
for cmd in [cc[:cc.index('-MD')]+['-c',str(src),'-o','cascade.o'],link]:
    print(shlex.join(cmd),flush=True)
    subprocess.run(cmd,cwd=out,check=True)
lines=Path('.work/simulator-build.txt').read_text().splitlines()
for i,line in enumerate(lines):
    for key,file in [('Study adapter',src),('Simulator binary',binary)]:
        if line.startswith(key+' SHA-256'):
            lines[i]=key+' SHA-256 '+hashlib.sha256(file.read_bytes()).hexdigest()
binary.with_suffix('.build.txt').write_text('\n'.join(lines)+'\n')
p=Path('runs/late-cascade')
(p/'binary.txt').write_text(str(binary)+'\n')
(p/'build.txt').write_text(binary.with_suffix('.build.txt').read_text())
