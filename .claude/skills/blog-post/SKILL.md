---
name: blog-post
description: Use when writing, editing or reviewing a post for this blog. Covers evidence, structure, English style, fact checks and the safety check before publishing.
---

# Writing a post

Aim for a post that an engineer doing the same job would send to a colleague. Posts are in English, for readers whose first language may not be English.

## 1. Before writing

Collect the evidence first: code, commits, run history, measurements, official documentation. Leave out anything without evidence, or say it is unverified.

Never invent the author's experience, feelings or motives. Ask when one is needed. If the author explains something in Korean, translate the meaning and keep their level of certainty.

## 2. Kinds of post

| Kind | Must include |
| --- | --- |
| Field note | The problem, how the cause was confirmed, the fix, what is still open |
| Trend experiment | Versions and environment, code to reproduce it, what went badly, when not to use it |
| Learning note | What was confusing, what was checked by hand, the official source |

A trend post never repeats an announcement. Run the tool, then judge whether it is useful for test automation or CI/CD. Check the latest version and the official documentation on the day of writing.

## 3. Structure

- Fill in `summary` with two or three results. Readers decide from this box, so give findings and numbers, not a list of topics.
- Put the problem or the conclusion in the first two or three sentences. No background or greeting first.
- Order the sections by what the reader wants to know next. The most surprising result comes early.
- Show the main finding as a figure when it has a shape: a delay, a comparison, a before and after. Put new figures in `src/components/figures/` and use MDX. Label invented sample data as an example.
- Use a numbered list for steps and an `h3` when a section answers a second question.
- List every source in `evidence`. Link code and runs by commit or run number so the link keeps showing the same thing.
- Make the headings tell the story on their own.
- Say what was given up, not only what was chosen.
- Show only the lines of code the text needs, and name the source with `file="path"`.
- End with the next step or an open question. Don't close with a summary.

## 4. Style

- Plain words, short sentences, one idea in each. Explain a term the first time it appears.
- Use "I" for the author's work and US spelling in posts.
- Avoid em dashes, emoji, bold lead-ins on list items, "not X but Y" contrasts, groups of three used for rhythm, and one-line dramatic closers.
- Avoid stock words: seamless, robust, leverage, unlock, powerful, dive in, game changer.
- Give times with a time zone.

## 5. Safety check before publishing

If any item fails, stop and tell the user.

- No names of companies, customers or test labs, and no internal schedules or document numbers
- No phone numbers, IP addresses, accounts, device identifiers or tokens in logs and screenshots
- No code or links from private repositories
- No long passages copied from paid or restricted specifications
- Evidence behind every number and quotation, and every link opens
- `gitleaks dir . --redact` passes

## 6. Front matter

```yaml
title: "A title with the words people search for"
description: "What was checked, in one or two sentences"
pubDatetime: 2026-01-01T00:00:00Z
tags: [lowercase-english]
summary:
  - "A result with its number"
evidence:
  - title: "The scheduled run on December 25"
    url: "https://github.com/..."
    shows: "What the reader will see there"
figure: schedule-delay # optional, a key in src/components/figures/index.ts
draft: true # remove after the user has approved the post
```

Name the file in lowercase English with hyphens. It becomes the address, so don't rename it after publishing.
