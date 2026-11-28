# Provider architecture

A provider implements a capability outside the trusted kernel state. The
boundary consists of:

1. `Provider`, the internal asynchronous execute/probe contract;
2. `ProcessProvider`, the kernel-side timeout and child-process controller;
3. `nous-provider-worker`, the one-shot protocol host;
4. backend adapters implementing deterministic, local, edge, or remote work.

## Process boundary

The kernel starts a worker for one request and exchanges one serialized command
through standard I/O. The worker cannot access kernel memory or the journal.
Its environment is cleared, after which only required process variables and an
explicitly allowlisted credential reference are supplied. Credential names are
configured through `NOUS_ALLOWED_CREDENTIALS`; credential values must never be
written to manifests, logs, receipts, or journal records.

Process separation contains worker crashes and gives the kernel a reliable
termination boundary. It is not a filesystem, network, or operating-system
sandbox. Deployment policy must provide those controls when required.

## Result normalization

Provider-specific output does not cross NKI directly. The worker response is
validated and converted to an `OperationReceipt`. Only the kernel may append
the corresponding commit. A crash or malformed response produces a structured
provider error without terminating the daemon.

The worker deadline and cancellation cover request delivery, pipe reads and
process exit. The worker is terminated and reaped before failure is returned.
Kernel reads up to 16 MiB of inline response JSON and keeps at most 64 KiB of
diagnostics while draining the rest. Oversized responses fail before decoding.
For large datasets, traces or solver outputs, use the distribution's artifact
path and return an artifact reference and digest in the response.

Provider code does not retry an operation. A lost response during IPC for a
remote operation with an effect contract leaves the original operation in
recovery. The kernel owns recovery according to the workload's delivery
semantics.

## Capability discovery

Capability probes use the same worker boundary. An adapter reports a
model-neutral capability manifest; capabilities not established by a probe are
reported as unknown. Remote adapters require HTTPS. Plain HTTP is restricted to
loopback services.

### Cloud proxy and certificate trust

Set these optional variables in the environment that starts `nousd` or `apeird`
when the built-in `openai-compatible` backend needs managed network access.
The same configuration applies to catalog probes and inference.

| Variable | Value |
| --- | --- |
| `NOUS_PROVIDER_HTTPS_PROXY` | HTTP or HTTPS proxy URL, including the scheme and port if required |
| `NOUS_PROVIDER_NO_PROXY` | Optional comma-separated host or IP exclusions for that proxy |
| `NOUS_PROVIDER_CA_BUNDLE` | Path to a PEM file of trusted CA certificates, up to 1 MiB |

The CA bundle adds to the platform trust store. Server certificate and hostname
verification stay enabled. An invalid proxy or CA configuration fails the call
before sending a request to the provider. Keep any proxy credentials in the
daemon's deployment configuration and protect the CA file from untrusted edits.

Kernel passes these variables only to the built-in cloud backend. They cannot
be set in an NKI request, used as model credential references, or inherited by
external provider programs, Ollama, or the built-in edge backend. Model
credential references still require separate authorization via
`NOUS_ALLOWED_CREDENTIALS`.

## Continuity

An observed provider failure is recorded as an abort. A continuity plan may
select a compatible provider, append a rebind record, and submit the remaining
logical step through the same authoritative execution path. It cannot change
hard capability, privacy, deadline, resource, or safety requirements.

The deterministic `reference`, `reference-delay`, and `reference-crash`
backends exist for conformance testing. They are not model implementations.
External services require separate configuration and qualification.
