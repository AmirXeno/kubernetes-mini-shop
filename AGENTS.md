# Project conventions

Edit templates and render.py. Keep generated manifests, credentials, actual addresses and kubeconfigs out of Git. Run python3 check.py with kubectl available. Check the rendered CSP after frontend edits. Keep the internal gateway private and the edge opt-in. Preserve non-root settings, limits, worker placement and the NetworkPolicy. Live tests need an explicitly selected lab and authorization. Document rollout, failure behavior and cleanup in README.md.
