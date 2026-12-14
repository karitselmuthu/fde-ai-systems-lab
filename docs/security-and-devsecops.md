# Application Security Testing (AST) & DevSecOps

This repository integrates four automated security layers in [.github/workflows/security.yml](../.github/workflows/security.yml) and local `make` targets while preserving the zero-cloud-cost local-first boundary.

## DevSecOps Tool Matrix

| Pillar | Tools Used | Scope | Enforcement |
|---|---|---|---|
| **SAST** (Static Application Security Testing) | `Ruff` (`S` security rules), `Bandit`, `Semgrep` (`p/python`, `p/secrets`) | Static AST, unsafe URL schemes, hardcoded secrets, injection patterns in `shared/` and `projects/` | Blocks CI (`security.yml` `sast` job) |
| **SCA** (Software Composition Analysis) | `pip-audit`, `Trivy` (`fs` vuln + secret) | Known CVEs in Python dependencies and leaked secrets across repository | Blocks CI on `HIGH` / `CRITICAL` (`sca` job) |
| **Container Security** | `Hadolint`, `Trivy` (`config` + `image`) | `Dockerfile.service` CIS/lint checks, `compose.yaml` misconfigurations, OS/Python package CVEs in built image | Blocks CI (`container-and-cwpp` job) |
| **CWPP** (Cloud Workload Protection Platform) | Hardened `compose.yaml` runtime + **Falco** ([falco-rules.yaml](../deploy/local/cwpp/falco-rules.yaml)) + opt-in **Kyverno** ([workload-policy.yaml](../deploy/cloud-optional/cwpp/workload-policy.yaml)) | Least-privilege runtime (`USER 10001:10001`, `read_only`, `cap_drop: ALL`, `no-new-privileges`), runtime shell/write detection, opt-in Kubernetes pod security enforcement | Validated in CI `container-and-cwpp` job |

## Running Security Scans Locally

```bash
# SAST (Ruff S rules + Bandit) & SCA (pip-audit)
make lint
make security

# Optional local Semgrep / Trivy / Hadolint (if installed)
semgrep scan --config p/python --config p/secrets shared projects
trivy config .
docker build -f deploy/local/Dockerfile.service -t fde-lab-service:local .
trivy image --severity HIGH,CRITICAL fde-lab-service:local
```

## CWPP Local vs. Cloud Mapping

- **Local (`deploy/local/cwpp/`):** Container hardening in `compose.yaml` + Falco runtime detection rules for unexpected shells, `/etc/shadow` reads, and writes outside `/tmp`.
- **Opt-In Cloud (`deploy/cloud-optional/cwpp/`):** Kyverno `ClusterPolicy` (`Enforce` mode) aligned with Kubernetes Pod Security `restricted` standard and compatible with cloud CWPP platforms (e.g., AWS GuardDuty Runtime Monitoring, Trivy Operator, Falco, or Wiz/Prisma runtime agents).
