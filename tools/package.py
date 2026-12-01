"""Build a deterministic, allowlisted static browser-game archive."""
import argparse, hashlib, json, pathlib, re, subprocess, tempfile, zipfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
FILES=('index.html','src/engine.mjs','src/tournament.mjs','src/challenge.mjs')
def package(out):
    sources={name:(ROOT/name).read_bytes() for name in FILES}
    for name,data in sources.items():
        code=data.decode('utf-8')
        blocks=re.findall(r'<script type="module">(.*?)</script>',code,re.S) if name=='index.html' else [code]
        if not blocks:raise RuntimeError(f'No browser modules in {name}')
        for block in blocks:
            for target in re.findall(r"\bfrom\s+['\"]([^'\"]+)['\"]",block):
                if not target.startswith('./'):raise RuntimeError(f'Unexpected dependency: {target}')
                resolved=(pathlib.PurePosixPath(name).parent/target).as_posix()
                if resolved not in sources:raise RuntimeError(f'Unpackaged dependency: {resolved}')
            with tempfile.TemporaryDirectory() as temp:
                p=pathlib.Path(temp)/'check.mjs';p.write_text(block,encoding='utf-8')
                subprocess.run(['node','--check',str(p)],check=True)
    manifest={name:hashlib.sha256(data).hexdigest() for name,data in sources.items()}
    sources['build-manifest.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'w') as archive:
        for name,data in sorted(sources.items()):
            info=zipfile.ZipInfo(name,(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
            archive.writestr(info,data)
    with zipfile.ZipFile(out) as archive:
        if archive.testzip() is not None or set(archive.namelist())!=set(sources):raise RuntimeError('Invalid archive')
        for name,digest in manifest.items():
            if hashlib.sha256(archive.read(name)).hexdigest()!=digest:raise RuntimeError(f'Hash mismatch: {name}')
    print(f'PASS: {out} ({out.stat().st_size} bytes; {len(sources)} files)')
    print('SHA-256: '+hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('out',type=pathlib.Path);package(parser.parse_args().out)
