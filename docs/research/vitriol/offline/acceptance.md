# Offline runtime controls

Use a trusted archive of 870a44f0abdb16f3d174865664fc69c8feb3fb62.
Start from two empty destinations. Require a downloaded CPython 3.12
wheel pair that matches both the PyPI metadata and the local SHA-256
allowlist. Reject a one-byte change, a missing wheel and attempted reuse
of an existing environment. Verify pip check with index and cache disabled
on installation. Use a fresh process without an editable install to
replay an independently pinned CLI record from a different environment.
Compare the replay bytes, regenerate the simultaneous tracer references
and check a loopback HTTP page and model response. No upload of wheels.
The two environments share the host OS and Python binary.
