# Architecture And Project Structure

Read this reference for new modules, architectural refactors, dependency-cycle work, or
project-structure audits.

## Establish The Source Of Truth

1. Resolve the target project from repository markers, workspace roots, active configuration, and
   nearby instruction files.
2. Read the closest applicable project guidance completely.
3. Inspect representative neighboring files, imports, tests, entry points, and runtime
   configuration.
4. Prefer current project evidence and installed documentation over remembered conventions.
5. Apply this reference only where the project has no stronger rule.
6. Mark unknown ownership, state, or configuration as unknown instead of guessing.

## Assign Ownership

Give every file and module a primary responsibility. A practical default separates:

- interaction and presentation: adapt input and render output;
- domain and application behavior: enforce rules, use cases, and state transitions;
- infrastructure and data: handle persistence, configuration, caching, transports, and external
  systems;
- assembly and lifecycle: construct dependencies, start the application, and release resources.

Treat this as a responsibility model, not a required directory naming scheme. Preserve a coherent
existing architecture when it provides equivalent boundaries.

Place a module in the lowest boundary that owns the responsibility:

- User-interface adaptation belongs with interaction code.
- Business rules and cross-boundary contracts belong with domain or application code.
- Storage, network, vendor, and operating-system details belong with infrastructure adapters.
- Construction and lifecycle wiring belong at the assembly boundary.

Do not place code in a generic shared directory merely because multiple callers use it. First
identify who owns the concept. If no stable owner exists, the abstraction may be premature.

## Enforce Dependency Direction

- Interaction code may invoke application behavior but should not reach directly into concrete
  persistence or transport implementations.
- Business behavior should not import concrete interface, database, network, vendor, or process
  implementations.
- Infrastructure implements contracts needed by higher-level behavior; it does not initiate
  higher-level flows by importing upward.
- The assembly boundary may know all concrete implementations only to wire them together.
- Modules at the same level may depend on each other only when the resulting graph remains
  acyclic.

Return values, callbacks, events, messages, and dependency injection are valid ways to communicate
without reversing dependency direction. Choose the simplest mechanism that preserves explicit
ownership.

## Control State And Lifecycle

- Prefer explicit dependencies over ambient mutable globals.
- Inject stateful repositories, gateways, clocks, queues, and external clients where replacement
  or testing matters.
- Keep entry points thin.
- Pair start with stop, subscribe with unsubscribe, open with close, allocate with release, and
  register with unregister.
- Assign ownership for each background task and resource so cleanup occurs exactly once.

## Preserve Naming And Path Integrity

- Use names that express domain responsibility rather than placeholders such as `misc`, `temp`,
  `manager2`, or `new`.
- Follow the existing language and framework naming conventions unless they conflict with an
  explicit project rule.
- Preserve exact path spelling and case.
- Keep public contracts stable unless the requested change authorizes a migration.
- Do not rename generated, vendored, framework-owned, or externally configured paths solely for
  stylistic consistency.

## Evolve Without Expanding Scope

- Apply the current standard to new or directly modified code.
- Report adjacent legacy violations without automatically repairing them.
- Make a broader migration only when it is required for correctness or explicitly requested.
- Before editing, state the owner and expected dependency edges.
- After editing, check imports, cycles, lifecycle symmetry, and any intentional exceptions.
