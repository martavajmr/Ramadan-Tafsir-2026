# GitHub setup for the Hausa Ramadan Tafsir Android 3.0 update

This package belongs in the **root** of the existing public repository:
https://github.com/martavajmr/Ramadan-Tafsir-2026 (branch main).
Do not delete or re-upload the original MP3 files. Merge these new folders with the repository.

## First upload
1. Extract this ZIP. Copy the contents to the repository root, including the hidden
   .github folder. The paths in GitHub must be:
   - catalogue/base-audios.json (480 original tracks)
   - catalogue/sources.json (list of additional sources)
   - catalogue/audios.json (917-track ready-to-use snapshot)
   - scripts/merge_tafsir.py
   - .github/workflows/tafsir-catalogue.yml
   - tests/test_merge.py
2. Commit/push the files to main. Check the URL in a browser:
   https://raw.githubusercontent.com/martavajmr/Ramadan-Tafsir-2026/main/catalogue/audios.json
   It should return a JSON array, not 404. Keep the repository public.
3. In repository Settings > Actions > General, ensure Actions are enabled and
   the workflow is allowed to write repository contents. Use a repository owner
   account to configure this. Do not share passwords or tokens.
4. In Actions, select "Update Ramadan Tafsir catalogue" > Run workflow > main.
   Check the job output. The workflow runs every six hours and also runs on demand.
   It pulls the live Rijiyar Lemo collection index and each yearly JSON, then
   publishes a merged catalogue. No MP3 is uploaded or transferred.
   Scheduled runs can be delayed by GitHub.
5. The separate Rijiyar Lemo workflow should also stay active so new years are
   discovered from the authorised source website. The main workflow follows it.

## Edit content without releasing another app
- Add existing-format audio records to catalogue/base-audios.json. Keep original
  IDs for unchanged recordings and give new records unique IDs and an explicit
  four-digit year. Use an authorised HTTPS stream. Preserve names/sheikhKey for
  existing scholars. Change name/logo consistently in base-audios.json and sources.json.
- To add another scholar or source, edit catalogue/sources.json. For an index with
  the same yearly schema, supply type yearly_collections, url, sheikhKey, sheikh and
  logo. The repository must expose ramadan-tafsir/YEAR.json relative to its index.
- For a source with a different structure, produce a flat array in the Android
  format and add {"type":"flat","url":"https://.../audios.json"}.
  Every row requires: id, file, title, sheikhKey, sheikh, session, day (integer or
  null), format, url, logo, year. For new scholars use an HTTPS photograph URL.
  Only use photographs and recordings you are authorised to distribute.
- Run the workflow manually to publish changes immediately, or wait for the next
  scheduled run. Do not manually edit generated catalogue/audios.json because the
  workflow overwrites it.
- Original records win for overlapping Sheikh/year/day/session. The new source
  can contribute missing days. IDs of the original 480 recordings are retained.
  If replacing a legacy stream, edit that row in base-audios.json.
- If any source errors or is incomplete, the script fails without overwriting the
  published snapshot. Review the Actions log. A source may be removed intentionally
  by removing its entry from sources.json.
- To bring back older catalogue content, revert the affected source/base edits and
  restore the last good generated catalogue from Git history.

The seed included here uses the saved Rijiyar Lemo archive dated 19 Dec 2026:
437 additional tracks across 17 years, 2007–2025 (not every year exists). The
working live GitHub catalogue may be newer. The first workflow run retrieves it.
No GitHub changes were made by the preparation of this package.

## Local validation
Python 3.12: python -m unittest discover -s tests -v
The seed and future-year test (2027 and 3000) passed during preparation.
