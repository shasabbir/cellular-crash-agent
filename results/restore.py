"""Verify all chunk hashes and stream regular files into a clone. Never overwrite a changed file."""
from pathlib import Path,PurePosixPath
import hashlib,tarfile,lzma,os,tempfile,argparse,json
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def restore(name,meta,target,check_only):
    dest=target.resolve()
    check=hashlib.sha256()
    n=size=0
    with tempfile.TemporaryFile() as tmp:
        for part in meta['parts']:
            if Path(part['file']).name!=part['file']:raise ValueError(part)
            data=(Path('evidence')/part['file']).read_bytes()
            if len(data)!=part['bytes'] or hashlib.sha256(data).hexdigest()!=part['sha256']:raise ValueError(part)
            tmp.write(data)
        tmp.seek(0)
        with lzma.LZMAFile(tmp,'rb') as stream,tarfile.open(fileobj=stream,mode='r|',bufsize=1024*1024) as tar:
            for t in tar:
                p=PurePosixPath(t.name)
                path=dest.joinpath(*p.parts)
                if (not t.isfile() or p.parts[0] not in ('.work','runs') or '..' in p.parts or
                    ':' in t.name or '\\' in t.name or not path.resolve().is_relative_to(dest) or path.is_symlink()):
                    raise ValueError(t.name)
                data=tar.extractfile(t).read()
                h=hashlib.sha256(data)
                check.update(t.name.encode()+b'\x00'+h.digest())
                size+=len(data);n+=1
                if check_only:continue
                if path.exists():
                    if sha(path)!=h.hexdigest():raise FileExistsError('Local file differs. Restore into a clean directory: '+str(path))
                    continue
                path.parent.mkdir(exist_ok=True,parents=True)
                with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:f.write(data)
                os.chmod(f.name,t.mode&0o755)
                os.replace(f.name,path)
        if check.hexdigest()!=meta['content_sha256'] or size!=meta['raw_bytes'] or n!=meta['files']:raise ValueError(name)
    print(name,n,size,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check-only',action='store_true')
    ap.add_argument('--target',type=Path,default=Path('.'))
    ap.add_argument('--groups',nargs='+')
    a=ap.parse_args()
    index=json.loads(Path('evidence/index.json').read_bytes())
    for name in a.groups or index:restore(name,index[name],a.target,a.check_only)
