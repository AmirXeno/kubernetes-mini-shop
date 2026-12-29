# Kubernetes Mini Shop

A two-worker Kubernetes lab for practicing service discovery, failure isolation and HTTP delivery. It uses BusyBox, static demo data and shell scripts. There is no checkout, persistent storage or payment integration.

    shop-client (every 10s) → shop-gateway → catalog + inventory + podecho
    optional Nginx → lab-web → shop-gateway

Each HTTP component has two replicas on distinct workers. The client has one. The internal lab requests 45m CPU and 72Mi memory across nine Pods. The optional edge brings the total to 55m and 88Mi across eleven Pods. The hard placement rule leaves a replica Pending during a worker outage. A single control plane remains a failure domain.

## Internal lab

Use Python 3.9+, kubectl, two Ready Linux workers with distinct hostname labels and access to busybox:1.37.0. Use a disposable context. Review the current context and confirm podecho-lab is unused. Substitute actual hostname label values for node-one and node-two. The renderer writes ignored local files and never applies them.

~~~sh
kubectl config current-context
kubectl get nodes -L kubernetes.io/hostname
kubectl get ns podecho-lab --ignore-not-found
python3 render.py node-one node-two
cd rendered/internal
kubectl create -f podecho.yaml
k() { kubectl -n podecho-lab "$@"; }
k rollout status deploy/podecho --timeout=120s
k create -f mini-shop.yaml
for app in catalog inventory shop-gateway shop-client; do k rollout status deploy/$app --timeout=120s || break; done
k get pods,svc,endpointslices -o wide
k exec deploy/shop-client -- wget -T 12 -qO- http://shop-gateway/cgi-bin/shop
k logs deploy/shop-client --tail=5
~~~

Expect four lines identifying the gateway, catalog, stock and echo replica. Startup errors can occur before dependencies are ready. A healthy local probe can coexist with a failing dependency. Compare the client log, ready endpoints and Pod events. Change shop-data and restart catalog and inventory sequentially to pick up values copied at startup.

## Optional web edge

From the repository root, render again with your two labels, private worker addresses, Nginx source IP and DNS name. The documentation addresses below are placeholders. Keep generated files private. If the internal lab is already running, create only lab-web.yaml in this step.

~~~sh
python3 render.py node-one node-two --addresses 192.0.2.10 192.0.2.11 --proxy 192.0.2.30 --domain shop.example.org
kubectl create -f rendered/edge/lab-web.yaml
kubectl -n podecho-lab rollout status deploy/lab-web --timeout=120s
~~~

Require an enforcing NetworkPolicy provider, a free NodePort 30089 and a private network. Keep the NodePort off public firewalls. Test both workers from Nginx at http://WORKER_IP:30089/cgi-bin/shop and verify another source is blocked. Validate the observed source after NAT. Only the filtered product JSON should be public.

Copy rendered/edge/web/index.html to /var/www/YOUR_DOMAIN/index.html. Point DNS to the proxy and configure HTTP-01 webroot validation first. Provision a certificate with Certbot and check the TLS include paths in rendered/edge/web/nginx.conf. Install this file as its own virtual host, validate with nginx -t and reload. Check the redirect, HTTPS, /api/shop and certificate renewal. After changing inline JavaScript, rerender both files together to update the CSP hash.

## Rehearsal and recovery

Watch client logs while restarting the inventory Deployment. Confirm replacement readiness and successful responses. Check FailedScheduling, image pulls and endpoint conditions before changing resources. Pause the client with kubectl -n podecho-lab scale deploy/shop-client --replicas=0 and restore it to 1 after the test.

To retire the lab, withdraw public DNS and the dedicated Nginx site first. From the repository root delete the optional edge with kubectl delete -f rendered/edge/lab-web.yaml. Then run kubectl delete -f rendered/internal/mini-shop.yaml. Delete the base Deployment and Service by name. Delete the namespace only after checking ownership and all contents. The base YAML includes a Namespace resource.

## Validation scope

The original lab ran on kubeadm 1.33 with Calico. This portable version uses substituted infrastructure values. Run python3 check.py to validate the templates locally with kubectl kustomize. Local checks do not prove live routing, TLS, or failure recovery.
