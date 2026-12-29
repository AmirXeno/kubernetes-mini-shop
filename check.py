"""Offline smoke checks using documentation-only addresses."""
from pathlib import Path
import shutil, subprocess, sys, tempfile
root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    shutil.copytree(root/"templates",work/"templates")
    shutil.copy(root/"render.py",work)
    for edge in (False, True):
        cmd = [sys.executable,"render.py","node-one","node-two"]
        if edge:
            cmd += "--addresses 198.51.100.10 198.51.100.11 --proxy 198.51.100.30 --domain demo.example.net".split()
        subprocess.run(cmd,cwd=work,check=True)
        path = work/"rendered"/("edge" if edge else "internal")
        files = sorted(p.name for p in path.glob("*.yaml"))
        (path/"kustomization.yaml").write_text("resources:\n"+"".join("- "+n+"\n" for n in files))
        result = subprocess.check_output(["kubectl","kustomize","."],cwd=path).decode()
        assert result.count("kind: Deployment\n")==5+edge
        assert result.count("kind: Service\n")==4+edge
        assert "node-one" in result and "node-two" in result and "worker-a" not in result
        assert ("type: NodePort" in result)==edge
        if edge:
            assert "198.51.100.30/32" in result
            conf = (path/"web/nginx.conf").read_text(encoding="utf-8")
            assert "demo.example.net" in conf and "198.51.100.11:30089" in conf
            assert "192.0.2." not in conf and "shop.example.org" not in conf
        print(path.name,"OK")
