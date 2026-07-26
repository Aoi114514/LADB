---
name: godot-csharp-project-standards
description: Enforce the Godot C# game-project engineering standard for runtime architecture, directory ownership, C# naming and member order, Godot lifecycle and resource use, modularity, tests, and Git hygiene. Use when Codex creates, edits, reviews, refactors, or organizes a Godot 4 C# project, including .cs scripts, scenes, resources, GameMain or GameManager startup code, gameplay/framework/UI modules, tests, addons, project layout, and ignore rules.
---

# Apply Godot C# Project Standards

Use this skill as the project-specific standard for Godot C# work. Follow explicit
user instructions and closer repository guidance first. Apply the standard to new
and directly modified content; do not turn a local change into a full repository
migration unless requested.

## Inspect Before Editing

1. Resolve the Godot project root from `project.godot`, the C# project file,
   repository markers, and nearby instructions.
2. Inspect the existing directory layout, scene ownership, script attachments,
   autoloads, generated files, and local Git changes.
3. Assign every touched file to one owner: entry, gameplay, framework, UI, data,
   assets, scenes, tests, addons, or editor tooling.
4. Read [references/standard-v1.0.md](references/standard-v1.0.md) completely
   before initializing or reorganizing a project, auditing compliance, or changing
   directory and Git policy.
5. Preserve framework-owned and user-authored files that are outside the requested
   scope. Report an existing structural conflict instead of silently relocating it.

## Preserve Runtime Responsibilities

Keep the runtime coordination flow:

```text
GameMain
  -> GameManager
      -> Gameplay
      -> Framework
      -> UI
```

- Keep `GameMain` as the startup and initialization entry.
- Keep `GameManager` focused on lifecycle coordination, module initialization,
  and global service ownership.
- Do not place concrete gameplay or UI business rules in `GameMain` or
  `GameManager`.
- Keep gameplay rules under `Gameplay`, reusable capabilities under `Framework`,
  and interface behavior under `UI`.
- Prevent UI code from reaching into combat or other gameplay internals. Connect
  modules through interfaces, events, or a message bus.
- Prefer focused components such as movement, combat, inventory, and quest
  components over an all-purpose player controller or universal manager.
- Avoid ambient global state and unnecessary singleton-style managers.

## Place Files by Ownership

- Store all C# scripts under `Src/`.
- Put startup scripts in `Src/Entry/`, domain behavior in `Src/Gameplay/`,
  reusable services in `Src/Framework/`, interface code in `Src/UI/`, narrowly
  owned helpers in `Src/Utility/`, and editor-only code in `Src/Editor/`.
- Keep `Data/` for data only; do not put business logic there.
- Keep `Assets/` for Godot resources only.
- Manage scenes independently under `Scene/`, not under `Assets/`.
- Separate unit, integration, performance, and temporary tests under `Test/`.
- Keep Godot plugins self-contained under `addons/<plugin_name>/`.
- Follow the exact directory tree and Git inclusion rules in the reference when
  creating or auditing a project.

## Write Consistent C#

- Use `PascalCase` for classes, public properties, and methods.
- Use `camelCase` for private fields.
- Match each C# filename to its primary class.
- Order class members as constants, static fields, instance fields, Godot
  lifecycle methods, public methods, protected methods, and private methods.
- Comment complex logic with the design reason, rejected alternative, constraint,
  or measured scale. Do not narrate an obvious statement.
- Keep modules cohesive and independently testable. Do not let a controller absorb
  movement, combat, inventory, quests, and equipment behavior.

## Respect Godot C# Lifecycle and Resources

- Use Godot lifecycle methods intentionally: `_EnterTree()`, `_Ready()`,
  `_Process()`, `_PhysicsProcess()`, and `_ExitTree()`.
- Do not access Godot nodes from a C# constructor.
- Use `Resource` for static authored data and ordinary C# classes for runtime
  state.
- Use `PackedScene` as the prefab mechanism.
- Avoid hard-coded resource and scene paths when an exported or injected
  reference can express ownership.

## Validate the Change

1. Confirm touched scripts live in the correct owning directory.
2. Check filename/type matching, naming, member order, and lifecycle use.
3. Check that entry objects coordinate rather than implement business rules.
4. Check that UI-to-gameplay communication uses an explicit boundary.
5. Verify generated caches and `Test/Temporary/` are not tracked.
6. Run the project's existing formatter, build, and relevant tests.
7. Report existing violations separately from the changes made for the request.
