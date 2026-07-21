# Hello

- Prefix: HELLO
- Status: in-progress
- Created: 2026-07-21

## Goal

A minimal, self-contained example that shows how `claude-code-ticket-kit` looks in practice: two tickets under one product prefix, a numbering table the injector will surface, and a `pm/projects/hello.md` file that satisfies the "project file must exist before the first ticket" rule.

## Non-goals

- Anything you'd actually ship. Everything here is demonstration content.

## Milestones

- [x] M1: Two example tickets exist and the write guard would deny a `HELLO-2` collision.
- [ ] M2: (open ended — this is a demo, not a real project.)

## Prefix strategy

`HELLO` is a product-name-style prefix (i.e. not a category or language), so the guard accepts it. The generic prefixes `ORG`, `DEV`, `RES`, `MKT`, `SAL` are also accepted by default.

## Related links

- Kit README: [../../../README.md](../../../README.md)
- Naming rules: [../../../docs/naming-rules.md](../../../docs/naming-rules.md)
