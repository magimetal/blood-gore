# Working on gore

- This repository owns the seeded simulation and RGBA painters. Keep the public rendering API independent of app state and UI frameworks. The app owns frame scheduling, branding, layout and quiet behavior.
- Use Blood 0.0.30. Run a focused test while editing, then follow [CONTRIBUTING.md](CONTRIBUTING.md) for the full checks and standalone example.
- The library, tests and demo use no capability grants or FFI. The library has no package dependencies. Keep the empty lockfile tracked. Get review before adding dependencies, capabilities or FFI.
- Test app integration in a disposable clone. Report package and app results separately. Do not publish a release or move an app pin as part of package review.
