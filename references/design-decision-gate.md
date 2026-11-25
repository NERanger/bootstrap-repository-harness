# User design decision gate

Documenting evidence-backed current behavior does not trigger this gate. Any material choice that changes or invents a design across the four areas below requires an explicit user decision before encoding it in authoritative docs or code.

## Trigger conditions

### Module changes

- Add, remove, split, merge, rename, or relocate a module.
- Change module purpose, non-goals, responsibilities, dependency direction, lifecycle, or code/test ownership.
- Move behavior, resources, or side effects between modules.

### State ownership changes

- Add a mutable state domain or another mutable copy of existing state.
- Change the authoritative owner, canonical representation, mutation path, persistence boundary, or reconciliation path.
- Change locking, queueing, transaction, conflict, recovery, or cleanup responsibility.
- Combine or redefine desired, observed, operation, cached, projected, or persisted state.

### Boundary changes

- Move a module, process, service, storage, external-system, or resource boundary.
- Introduce a new adapter, repository, service, worker, subprocess, remote call, or cross-layer dependency.
- Allow a new direct access path, side effect, or resource lifecycle owner.

### Contract changes

- Add or change a public API, internal interface, event, schema, configuration, persisted format, CLI, script, IPC, or lifecycle contract.
- Change fields, errors, versions, compatibility, ordering, timeouts, idempotency, availability, or migration semantics.
- Expose lower-level capability as a new public or cross-module interface.

## Consolidated decision packet

Batch related decisions into one request containing:

1. **Current behavior and evidence**: exact file paths, tests, schemas, or runtime observations.
2. **Problem and affected areas**: which modules, state domains, boundaries, or contracts are touched.
3. **Viable options**: include the simplest viable option, established patterns from precedent research, and keeping the current design where meaningful.
4. **Recommendation**: one recommended option with concrete tradeoffs.
5. **Structural impact**: module, state ownership, boundary, and contract effects.
6. **Removal and breaking impact**: affected active contracts; do not assume a compatibility or migration layer.
7. **Verification and operational impact**: testing, deployment, safety, and any justified rollback steps.
8. **Exact decision required**: the specific choice the user must make.

## Handling responses

- A broad request ("improve the architecture", "refactor this") does not approve a specific design.
- An explicit user instruction naming the intended design counts as the decision. Record it rather than asking again.
- If the user defers a decision, record it as `unresolved` with its evidence and impact. Never present the recommended option as settled architecture, and do not implement design-dependent edits.
