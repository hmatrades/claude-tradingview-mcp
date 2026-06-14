## What this changes

<!-- brief description -->

## Read-only checklist (required)

- [ ] This PR adds **no** tool that can place/modify/cancel an order
- [ ] This PR adds **no** alert-write, money-movement, or "paper trading" capability
- [ ] `safety.ALLOWED_TOOLS` is unchanged, **or** any new tool is genuinely read-only
- [ ] `pytest tests/test_safety.py` passes locally

> Maintainers will not merge any PR that adds a write tool. The CI `safety-gate` job
> enforces this; please don't try to route around it.

## Testing

<!-- how you verified it -->
