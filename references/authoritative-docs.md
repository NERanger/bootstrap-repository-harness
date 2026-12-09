# Authoritative documentation guide

Use the repository's existing documentation layout. Create only the docs justified by real repository content, such as architecture and module boundaries, state ownership, contracts, contribution standards, testing and environment gates, configuration/deployment/rollback, observability, script interfaces, or module summaries.

Maintain a documentation index listing each document's purpose and authority. Keep current sources of truth separate from proposals, TODOs, and historical evidence. Avoid vague catch-all files when a precise topic name fits.

## Writing discipline

- **One doc, one mode (Diataxis)**: keep **reference** docs dry and factual (architecture maps, state tables, schemas, contracts), **how-to** docs purely action-oriented (runbooks, testing gates, release steps), and **explanation** docs focused on rationale and tradeoffs (ADRs, design history). Split and link rather than mixing modes.
- **Concrete prose**: name real symbols, paths, flags, and commands. Cut filler, hedging, abstract buzzwords, and sentences that could be pasted unchanged into any other repository.
- **Link enforcement**: when a rule is already enforced by tests, schemas, linters, CI, or scripts, link directly to that entry point. For repositories with existing technical debt or ongoing migrations, document existing baseline/ratchet gates (freezing legacy counts while blocking new violations) rather than rewriting them as aspirational prose rules; do not add unapproved enforcement scripts.
- **Test-layer ownership**: when a repository maintains multiple test layers (unit, contract/service, E2E/browser), record which risk belongs to which layer (`one risk = one owning layer`) so domain logic stays in fast tests instead of duplicating into slow end-to-end suites.

## Module documentation

For each material module, record:

- Purpose and explicit non-goals.
- Behavior, resources, and runtime state it owns.
- Inputs, outputs, and provided contracts.
- Allowed dependencies and forbidden dependency directions.
- Startup, shutdown, and failure responsibilities.
- Code path patterns and test families.
- Deeper source documents and unresolved decisions.

Separate runtime state ownership from human or team code ownership with distinct labels.

## State ownership documentation

For every important mutable state domain, record:

| Field | Required meaning |
| --- | --- |
| State domain | Precisely named mutable state |
| Authoritative runtime owner | The single component with authority over transitions |
| Canonical representation | The authoritative object, store, external resource, or device truth |
| Mutation authority | The only supported command or write path |
| Readers and projections | Read-only consumers, caches, snapshots, API views, and UI models |
| State categories | Desired, observed, operation, cached, projected, and persisted state kept distinct |
| Concurrency ownership | Locks, queues, transactions, sequencing, and conflict rules |
| Lifecycle ownership | Initialization, readiness, shutdown, reconnect, and cleanup responsibility |
| Persistence boundary | Durability, migration, restore, and retention behavior |
| Recovery and reconciliation | Restart, drift, disconnect, partial failure, and retry behavior |
| Uncertainty semantics | Explicit unknown, unavailable, stale, and degraded representation |
| Events and observability | Owner of transition events, audit records, and diagnostics |
| Test ownership | Test layers and contract assertions that prove state behavior |
| Forbidden writers | Components explicitly prohibited from direct mutation |

Enforce these invariants:

1. One mutable state domain has one authoritative runtime owner.
2. All state transitions go through that owner's documented mutation path.
3. Caches, snapshots, API responses, UI models, and derived projections are not authoritative unless approved design says so.
4. Desired, externally observed, in-progress operation, and persisted state are not interchangeable.
5. Duplicate mutable state requires an approved synchronization, staleness, and recovery contract.
6. The owner handles validation, transition serialization, lifecycle, failure semantics, observability, and behavior-level tests.
7. Unknown or unavailable state stays explicit; never convert it into guessed success or a convenient default.
8. Cross-layer or cross-module direct writes bypassing the owner are forbidden.

If evidence does not establish one owner, record `Ownership unresolved`, list the candidate owners and conflicting writers, and trigger the design decision gate.

## Boundary documentation

For each important boundary, record:

- What lies on each side.
- Allowed data and control flow.
- Allowed and forbidden dependency directions.
- Where validation and error translation happen (validate and narrow types at the boundary; trust internal types inside).
- Who may perform side effects.
- Who owns startup, shutdown, timeouts, and cleanup.
- Observed external-system quirks or version differences that adapters normalize, linked to boundary tests rather than left as folklore.
- Which tests prove the boundary holds.

Lower-level capability does not authorize public exposure. Crossing a boundary requires an approved contract, validation, error semantics, observability, tests, and retirement or rollback handling where risk warrants it.

## Contract documentation

Contracts cover APIs, module interfaces, events, configuration, persisted formats, CLIs, scripts, IPC, and lifecycle behavior. For each important contract, record:

- Contract name, owner/provider, and consumers.
- Transport or invocation path.
- Request/input and response/output schema.
- Versioning and any explicitly required compatibility policy (compatibility is not a default objective).
- Error, availability, retry, timeout, ordering, and idempotency semantics.
- Security, privilege, and side-effect classification.
- Deprecation, retirement, and direct-removal behavior.
- Contract tests and generated-schema checks.
