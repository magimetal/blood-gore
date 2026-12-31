# Contributing

Use Blood 0.0.29. Start a branch from an up-to-date `origin/main` and run the checks from the repository root. Comparing `main` with itself checks no changes.

```sh
blood pkg fetch
blood check --frozen
blood lint
blood test .
BLOOD_NO_VERDICT_CACHE=1 blood test . --release --guard
test -f package.lock
git ls-files --error-unmatch -- package.lock
git diff --exit-code HEAD -- package.lock
git diff --check
git diff --cached --check
git diff --check origin/main...HEAD
```

Keep the generated `package.lock` tracked, even though its dependency list is empty. If dependencies change, regenerate the lock with `blood pkg lock` and review the diff. Propose any new dependency, capability or FFI use before adding it.

After committing, run `python3 -B scripts/check-readme.py --local` to test the committed README against a disposable Git copy. After pushing, run `python3 -B scripts/check-readme.py --public` from a clean copy of that commit. The public check locks the exact commit from GitHub in a fresh consumer. A candidate check does not verify a release.

Keep scheduling, branding, layout and quiet behavior in the app. Use a fixed seed and compare pixel output when changing the simulation or painters. Explain public API changes in the PR.
