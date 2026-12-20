# Terraform for the Entropi host

This stack describes the machine that actually runs Entropi today: host `fedora`, Fedora Linux 43, x86_64, rootless Podman. Plan and apply refuse any other host.

The FastAPI image and the llama.cpp image are built on that host. The GGUF stays in `models/` on disk and is bind-mounted read-only at `/models`. Chroma data lives in a Podman volume. Secrets stay in the environment or in a gitignored `terraform.tfvars`. They do not belong in the image or in git.

## Plan, then apply

Rootless Podman needs its API socket:

```bash
systemctl --user start podman.socket
```

Put a GGUF at `models/model.gguf` before the runner can stay healthy. Then, from this directory:

```bash
terraform init
terraform plan
```

Read the plan. Apply only after that:

```bash
terraform apply
```

The site still talks to `http://127.0.0.1:8000`. Start the frontend with `./dev.sh` or `npm run dev` in `frontend/`.
