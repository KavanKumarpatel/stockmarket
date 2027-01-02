# Gujarat CCE Current Affairs

A Gujarati-first current-affairs and MCQ preparation site for GSSSB CCE Group-A and Group-B candidates.

## Project structure

- `web/` — static GitHub Pages website, daily notes, MCQ practice and PDF archive.
- `content/current-affairs/YYYY-MM-DD.json` — editorially prepared daily notes and MCQs.
- `content/source-inbox/YYYY-MM-DD.json` — automatically collected PIB source candidates for review.
- `scripts/collect_pib_sources.py` — downloads PIB RSS candidates; it does not publish or summarize them.
- `scripts/build_current_affairs_pdfs.py` — builds Gujarati daily PDFs and a Sunday weekly revision PDF from approved content.
- `.github/workflows/current-affairs-publish.yml` — scheduled daily build (06:17 Asia/Kolkata).

## Editorial and publishing workflow

1. Review source candidates in `content/source-inbox/`.
2. Create the matching date file in `content/current-affairs/` using the schema in `content/current-affairs/README.md`.
3. Add original Gujarati explanations and MCQs. Every factual item must include a primary source URL.
4. Keep `status` as `draft` during review. Change it to `approved` only after fact-checking.
5. The scheduled workflow generates a daily PDF for the current date and, on Sunday, a combined 7-day weekly PDF. The website indexes and downloadable PDFs are committed automatically.

Draft content is never published. If an approved daily JSON file does not exist, the PDF build is skipped rather than creating placeholder facts or guessed MCQs.

## Official starting points

- GSSSB: https://gsssb.gujarat.gov.in/
- OJAS: https://ojas.gujarat.gov.in/
- GSSSB Advertisement 468/2026-27: https://ojas.gujarat.gov.in/ojas1/AdvtDetailFiles/GSSSB_202627_468.pdf
- PIB press-release RSS: https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1

## Important notes

- The public site is an independent educational project, not an official GSSSB website.
- Verify every news item's publication date and event date separately.
- The PIB feed collector is a source-inbox tool, not an automatic editorial engine. Human/editorial verification is required before publication.
- GitHub Actions scheduling runs from the repository's default branch and may be delayed during periods of platform load.
