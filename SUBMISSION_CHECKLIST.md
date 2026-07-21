# GitHub and Devpost submission checklist

## Before pushing

- [ ] Replace `YOUR_GITHUB_REPOSITORY_URL` in `README.md` after creating the repository.
- [ ] Confirm `git status --ignored` does not include `.env`, `db.sqlite3`, `.venv` or `LOCAL_README.md` as tracked files.
- [ ] Run `python manage.py test`.
- [ ] Run `python manage.py collectstatic --noinput` with production environment variables.
- [ ] Add screenshots or a short demo video to the Devpost submission.
- [ ] Verify every displayed real bond links to its official source.
- [ ] Do not include personal API keys or the local admin password.

## Suggested Devpost metadata

**Project name:** BondRadar AI

**Tagline:** Discover new bonds, trace every term and understand the risks in plain English.

**Built with:** Python, Django, OpenAI Responses API, Pydantic, SEC EDGAR, SQLite/PostgreSQL, HTML and CSS.

**Repository:** Add the public GitHub URL.

**Demo:** Add the deployed application URL or a narrated video link.

**Project story:** Copy [PROJECT_STORY.md](PROJECT_STORY.md) into the Devpost “About the project” field.

## Suggested demo sequence

1. Open the new-issue catalogue.
2. Sort by yield or coupon and explain why return must be read beside risk.
3. Open a real bond and show its official SEC evidence.
4. Compare two bonds side by side.
5. Show the OpenAI-generated summary and educational risk rationale.
6. Open Bond Knowledge and demonstrate the cash-flow and trading lessons.
7. Briefly show the admin review inbox and explain the provenance-first workflow.
