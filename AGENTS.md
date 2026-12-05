# Market Sentinel — coding instructions

This is an independent, small Python utility. It is not a Wheelwright component.
Read `README.md`, current code and relevant tests before changing behavior.

- Keep work within the current assignment. Do not add indicators, market data,
  persistence, scheduling or other subsystems before they are commissioned.
- Keep calculations deterministic and independent of acquisition, scheduling,
  persistence and notification transport. Preserve completed-session, full-precision
  crossing semantics and independent symbol/indicator event identities.
- Keep credentials, personal data, runtime databases and logs outside Git. Never
  print secrets or raw provider errors that could contain them. Use synthetic
  credentials in tests; do not retrieve the operator's real credentials for tests.
- Routine tests must be offline, with network and credential-store access mocked.
  Test behavioral changes and report actual results and limitations.
- A provider's API acceptance is not confirmed phone receipt. Live notification
  tests require explicit operator authorization after provider setup.
- Inspect Git status and remote state before edits and before publishing. Preserve
  unrelated work; commit small, reviewable changes and verify the remote result.
- Favor a few concrete functions over a general framework. Keep dependencies and
  documentation proportionate. Do not import Wheelwright governance or create
  roadmaps, ADR registries, parking lots, journals or multi-actor machinery without
  a demonstrated need and an explicit assignment.

## Development storage on the Principal’s Mac

On this Mac, use `~/dev/<workstream>/` for new bulk research outputs,
simulations, retained review artifacts and scratch data. The 250 GB external
APFS partition mounts directly at `~/dev` by UUID through `/etc/fstab`; it is
separate from the Time Machine partition. Before creating outputs, check its
mounted volume UUID with
`diskutil info -plist`; it must be `2DA80A8C-F67A-4C73-BFD9-31C986189F2C`.
If the volume is absent, wrong or lacks sufficient space, stop the affected job;
do not recreate `~/dev` or silently fall back to internal storage, Downloads,
Application Support or internal temporary directories for bulk outputs.

Existing operational runtime, databases, credentials, shared locks/pacing,
active source checkouts and essential agent state keep their current locations.
This rule does not authorize moving them or deleting retained evidence. Existing
migration links must be preserved. Other machines and cloud runners require
their own verified storage mapping; never create this Mac’s paths there. These
are agent instructions, not demonstrated sandbox enforcement.
