# Isolated review patches

These are preserved, unapplied review diffs, not rollout instructions. Rebase and regenerate manifests after integrating with any changed engine tree.

- loci.patch: based on main 0ba44beb4664ca149d6cd5cd94a8d580791f4f3b; SciPy test dependency and compatibility-preserving lint correction; historical workstation suite 298 passed.
- arc-pr24.patch: based on 1a09ba3c4fa9250b7c6810b1e14a3ba541df825a; psutil dependency; historical isolated suite 141 passed.
- loci-pr13-complete.patch: based on c6ac851ba74dc225e5d92589817cc48caeeced22; import correction and manifest. Semantic harm-grade test still fails. Do not deploy this candidate.

These patches do not include other agents' PR19 repair or private materials. Live databases and service configuration are not changed.
