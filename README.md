# bagorrr.github.io

Static bilingual public candidate profile for GitHub Pages.

The repository is deliberately separated from the private AI Job CRM. It may contain only an explicitly approved public profile snapshot and the files generated from it. Airtable IDs, tokens, vacancy data, application drafts, internal notes, and unapproved claims are forbidden.

## Publication flow

1. Copy `profile.snapshot.example.json` to `profile.snapshot.json`.
2. Replace the example values only with candidate-approved public facts.
3. Set `approved` to `true` only after the candidate approves that exact snapshot.
4. Run `python3 -m unittest discover -s tests -v`.
5. Run `python3 scripts/render_profile.py profile.snapshot.json --output dist` and review `dist/`.
6. Use the manual `Deploy approved profile` GitHub Actions workflow only after a separate publication confirmation.

The live site is intentionally not deployed until the first real snapshot is approved.
