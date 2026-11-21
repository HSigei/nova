---
name: write-document
description: Write a document people will read - report, proposal, memo, essay, assignment, letter, README, documentation - in Markdown, Word (.docx) or PDF, with a clear structure and checked facts. Use for "write a", "draft", "document", "assignment", "proposal", "make a report".
roles: [researcher, builder, critic]
checks:
  - The document follows any format, length, sections and citation style the user gave.
  - The file opens (for .docx/.pdf, it was re-opened or converted after writing to prove it isn't corrupt).
  - Headings, lists and tables render properly; no leftover placeholders like TODO, [insert], lorem ipsum.
  - Facts and references are real and checked; nothing is invented.
---

# Write a document

1. **Brief**: audience, purpose, length, format, deadline style (formal/plain), required sections or rubric. If the user gave a rubric or template, follow it point by point.
2. **Outline first**: headings with one line each on what goes there. For long pieces, write the outline to the file before the prose.
3. **Draft** in plain, specific language: short sentences, one idea per paragraph, concrete examples and numbers. Lead each section with its point.
4. **Facts and citations**: research anything you state as fact (see research-report). Use the citation style asked for (APA/Harvard/IEEE); every reference must be real and reachable.
5. **Format**:
   - Markdown: `.md` with proper headings.
   - Word: build with `python-docx` (install if missing): real heading styles, tables, page numbers if long. Re-open the file with python-docx after saving to prove it's valid.
   - PDF: write Markdown/HTML then convert (e.g. a headless browser print), and check the page count.
6. **Review pass**: read it as the audience. Cut filler, check every requirement in the brief is met, run a spell check of names and terms. Report the file path and a 3-line summary.
