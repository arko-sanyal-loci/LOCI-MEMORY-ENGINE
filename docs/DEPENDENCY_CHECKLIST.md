# Dependency checklist

Use this before changing `pyproject.toml`, a requirements file, a GitHub Action, a system package, or a tool used to build documentation.

- [ ] State why the dependency is needed and which feature imports or executes it.
- [ ] Choose the narrowest scope: required runtime dependency, optional extra, development tool, or documentation tool. Keep deployment installs free of tools they do not run.
- [ ] Check Python version support and compatibility with the existing `[dev]`, `[mcp]`, and `[bridge]` extras; check platform support for Linux and the intended laptop.
- [ ] Choose a bounded version range where compatibility is known, and record why a tighter pin is necessary if used. Update any lock or constraints file that actually governs installation.
- [ ] Review the license, maintenance state, and known security advisories. Never add credentials to dependency URLs or tracked configuration.
- [ ] Install from a clean environment; run the relevant tests and build steps, including the new feature's test.
- [ ] Document setup and rollback, update `CHANGELOG.md`, and state the dependency impact in the pull request.

For the push guide PDF, `reportlab` is confined to the optional `[docs]` extra. The engine does not import it at runtime. Regenerate the PDF with `python scripts/build_push_guide_pdf.py` after editing `docs/PUSH_GUIDE.md`.
