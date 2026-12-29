"""Render local manifests without contacting a cluster or reading credentials."""
import argparse
import base64
import hashlib
import ipaddress
from pathlib import Path
import re

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("workers", nargs=2, metavar="HOSTNAME")
parser.add_argument("--addresses", nargs=2, metavar="WORKER_IP")
parser.add_argument("--proxy", metavar="NGINX_IP")
parser.add_argument("--domain")
args = parser.parse_args()
edge = bool(args.addresses or args.proxy or args.domain)
def label(value):
    return re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value)
if len(set(args.workers)) != 2 or not all(map(label, args.workers)):
    parser.error("Use two distinct lowercase hostname labels without dots.")
values = dict(zip(["worker-a", "worker-b"], args.workers))
files = ["podecho.yaml", "mini-shop.yaml"]
if edge:
    if not (args.domain and args.proxy and args.addresses):
        parser.error("Provide --domain, --proxy and --addresses together.")
    if len(args.domain)>253 or "." not in args.domain or not all(map(label,args.domain.split("."))):
        parser.error("Expected a lowercase DNS name.")
    ips = [str(ipaddress.IPv4Address(x)) for x in args.addresses + [args.proxy]]
    if len(set(ips)) != 3:
        parser.error("Worker and proxy addresses must be distinct.")
    values.update(zip(["192.0.2.10", "192.0.2.11", "192.0.2.30"], ips))
    values["shop.example.org"] = args.domain
    files += ["lab-web.yaml", "web/index.html", "web/nginx.conf"]
out = root / "rendered" / ("edge" if edge else "internal")
pattern = re.compile("|".join(map(re.escape,values)))
for name in files:
    text = (root/"templates"/name).read_text(encoding="utf-8")
    if name.endswith(".yaml"):
        text = text.replace('["worker-a", "worker-b"]', '["%s", "%s"]' % tuple(args.workers))
        text = text.replace("192.0.2.30/32", values.get("192.0.2.30","192.0.2.30")+"/32")
    if name == "web/nginx.conf":
        text = pattern.sub(lambda m: values[m.group()], text)
        script = (out/"web/index.html").read_text(encoding="utf-8").split("<script>")[1].split("</script>")[0]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        text = re.sub(r"'sha256-[^']+'", "'sha256-"+digest+"'", text)
    target=out/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(text.encode())
    print(target.relative_to(root))
