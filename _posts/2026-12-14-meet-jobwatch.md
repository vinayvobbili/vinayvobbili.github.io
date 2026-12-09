---
title: "Meet jobwatch: New Roles at the Companies You Pick, Ranked for You"
image:
  path: /assets/img/posts/meet-jobwatch-hero.png
  alt: "jobwatch's daily loop: it watches the job boards of the companies you pick, ranks what's new by fit, you queue or skip each one, then you apply and it tracks the stages; it runs on your computer and never applies for you"
description: "jobwatch watches the job boards of the companies you pick, ranks the new roles that fit you, tracks each application and never applies for you."
date: 2026-12-14 09:00:00 -0500
categories: [Open Source, Python]
tags: [jobwatch, job-search, open-source, python, mcp, local-first, fit-scoring]
accent: violet
pin: true
---

## TL;DR

[**jobwatch**](https://vinayvobbili.github.io/jobwatch/) watches the job boards of
the companies you care about. Each day it shows you the **new** roles that match
you, best fit first. You make a quick call on each one, apply on the company's own
site, and jobwatch keeps track of where every application stands. It runs on your
computer, and **it never applies for you**.

<div class="tldr-cards">
<div class="tldr-card"><span class="tldr-num">2</span><span class="tldr-sub">commands once you have uv: install it, then <code>jobwatch ui</code></span></div>
<div class="tldr-card"><span class="tldr-num">4</span><span class="tldr-sub">short setup steps, and you can skip any of them</span></div>
<div class="tldr-card"><span class="tldr-num">0</span><span class="tldr-sub">applications it sends for you, by design</span></div>
</div>

## 🎯 Who it's for

- You have a list of companies you'd love to work at, and you want to hear the
  day they post a role that fits.
- You'd rather read a short, ranked list than scroll an aggregator full of
  reposts.
- You want to write your own applications, not have a bot send hundreds of them.
- You use Claude: jobwatch is also an MCP server and a Claude Code plugin, so
  Claude can run your search with you.

## 💡 Why it exists

Companies already publish their open roles on their own job boards: Greenhouse,
Lever and many others. A role shows up there the day it's posted,
often with a real pay range. jobwatch reads those boards for the companies you
list, keeps only the roles that pass your title, place and pay filters, and ranks
them. With a resume added, it can also give the top few a fit score: which of the
posting's must-haves your resume shows, and which it doesn't.

It stops short of applying, on purpose. Tools that auto-apply to hundreds of jobs
rarely work: recruiters recognize mass applications, some companies cap how many
roles one person can apply to, and forms ask legal questions (work authorization,
export control, signatures) that you answer yourself. So jobwatch's job is to make
sure you never miss a role worth applying to, and to keep the rest of the search
in one place.

## 🚀 Start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), which
brings Python with it (on a Mac, `brew install uv` works too), then jobwatch:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh    # Mac or Linux
uv tool install jobwatch
jobwatch ui
```

On Windows, install uv with
`powershell -c "irm https://astral.sh/uv/install.ps1 | iex"` (or
`winget install astral-sh.uv`), then run the same two jobwatch commands. Already
have Python? `pipx install jobwatch` works too. For fit scores, install with the
scoring add-on instead: `uv tool install "jobwatch[score]"`.

A page opens in your browser and walks you through four short steps: about you
and your resume, the jobs you want, the companies to watch, and (optionally) fit
scores and job-alert emails. Then press **Check for new jobs**. These steps are
checked against **jobwatch 0.16.0**.

![jobwatch's first-run welcome: Pip the mascot says "Hi, I'm Pip! Let's set things up", a Let's start button, and a three-panel cartoon: say what you want, see what matches, you press Submit](/assets/img/posts/meet-jobwatch-welcome-light-shot.webp){: .light .shadow .rounded-10 width="1600" height="1000" }
![jobwatch's first-run welcome: Pip the mascot says "Hi, I'm Pip! Let's set things up", a Let's start button, and a three-panel cartoon: say what you want, see what matches, you press Submit](/assets/img/posts/meet-jobwatch-welcome-dark-shot.webp){: .dark .shadow .rounded-10 width="1600" height="1000" }
_The first-run welcome, with Pip._

Prefer to stay in Claude? In Claude Code, run
`/plugin marketplace add vinayvobbili/jobwatch`, then
`/plugin install jobwatch@jobwatch`, and ask something like "watch Globex for
product designer roles". Claude Desktop users can install the
[jobwatch.mcpb extension](https://github.com/vinayvobbili/jobwatch/releases/latest/download/jobwatch.mcpb)
instead.

## ☀️ A day with jobwatch

**Today** is where you start: the new roles from the companies you watch, best
fit first. Each card shows the pay, where the job is, the fit score with the gaps
it found, and anyone you know at the company.

![jobwatch's Today tab on made-up data: a Senior ML Platform Engineer role at Initech with a fit score of 82, its posted pay range, why it fits and its gaps](/assets/img/posts/meet-jobwatch-today-light-shot.webp){: .light .shadow .rounded-10 width="1600" height="1000" }
![jobwatch's Today tab on made-up data: a Senior ML Platform Engineer role at Initech with a fit score of 82, its posted pay range, why it fits and its gaps](/assets/img/posts/meet-jobwatch-today-dark-shot.webp){: .dark .shadow .rounded-10 width="1600" height="1000" }
_Today, on made-up demo data: every company, person and figure here is invented._

From there, the loop is short:

1. **Decide.** Queue the roles worth applying to, skip the rest.
2. **Prepare.** With [resume-kit](https://github.com/vinayvobbili/resume-kit)
   installed, **Prepare** on a queued job offers a resume tailored from your
   confirmed facts, an ATS keyword check and, when you ask, a cover letter.
3. **Apply.** On the company's own site. A
   [Chrome extension](https://chromewebstore.google.com/detail/jobwatch-application-fill/abackmpdpfflgiaccgfkababjplgolfi)
   can fill the form from your details and earlier answers for you to review
   (more [below](#-filling-a-form)). You press Submit.
4. **Track.** Every stage, the next step, follow-up drafts for the ones gone
   quiet, a prep sheet for each interview, and pay compared side by side when
   offers come in.

## 📝 Filling a form

The extension does the typing and leaves the judgment to you.

![A made-up Initech application filled by the extension: each suggested answer sits in its box under a "jobwatch suggested: check" tag, and the side panel says 6 filled, 5 suggested to check, 1 needs you, with a Next line](/assets/img/posts/meet-jobwatch-form-shot.webp){: .shadow .rounded-10 width="1600" height="1000" }
_A made-up form and made-up details. The pay hold is off here, so the figure went in with the rest._

- **Suggestions are marked.** Ask for drafts and each one goes into the form
  tagged "jobwatch suggested: check", with Looks right and Undo, and the fact
  behind it on hover where there is one. It never writes over what you typed or
  picked. Drafting without a click is a setting you turn on (with a model on your
  own computer, it suggests without asking).
- **Wait for my click.** Some sites save a box the moment it changes, so a pay
  answer reaches the page only when you press **Put in form**. That setting is on
  for pay from the start, and you can turn it on for self-identification
  answers. The pay figure it proposes comes from
  plain rules on the posted range and your own target, with no model call, and
  your floor is never put on the page.
- **Your edits carry forward.** What the form held when you pressed Submit is
  kept. A short answer can be filled again when a later question reads close
  enough. An essay is never pasted into another application: it is shown to you
  to start from, and can support a new draft. This is reuse of your own saved
  answers, not a model learning your style.
- **What you sent, kept.** Each application keeps the resume, cover letter and
  answers that went with it. **You asked** shows the pay you named, when the
  answer was a clear yearly dollar figure or range.
- **A slim side panel.** One line says what is filled, what to check and what
  needs you. A **Fill N answers** button does the sure ones, and a **Next** line
  names your next step.

It also reads what a form says about AI. A question with words aimed at an AI is
left for you. "Don't use AI" gets no help, "use your own words" gets only cues
from your stories and resume, and a page that forbids AI gets no drafted essay or
cover letter. A line aimed at AI in a job posting is left out of drafts and shown
to you.

These need the extension that matches this release. The Chrome Web Store reviews
each version, so check the version it offers: 0.13.0 has none of the above.

## ✨ Also new

Since the last post about jobwatch:

- ⚡ **Quick triage.** Today's jobs one at a time, large, decided from the
  keyboard: Q queues, S skips, U takes the last call back. Each card has what a
  quick call needs: pay, the place and its office days, the fit and its gaps, who
  you know there, the must-haves the posting states. Pip cheers you on. Nothing is
  applied or sent.
- 📊 **An Insights tab.** Your applications as numbers, trends and comparisons,
  worked out on your computer: how many heard back or reached a person, the
  funnel from applied to offer, replies by week or month, and a "what this
  suggests" list. It calls something a pattern only once it holds up against
  chance across every comparison made, so a lucky streak isn't sold as a lesson.
- 🐣 **A livelier first run.** A welcome with Pip, a three-panel cartoon of how
  jobwatch works, and a row that shows which of the four steps you're on.
- 💵 **LinkedIn pay and posted date are kept.** A LinkedIn job read in your
  browser keeps the pay and the "posted 3 days ago" its page shows, instead of
  saying "pay unknown" (extension 0.14.3 or newer).
- 🚫 **Must-haves you'd answer No to are flagged.** A posting that requires what
  your own settings say you don't have (an active clearance, a degree above yours,
  more years of a skill than you have) shows that line on its card and leaves
  Today's picks. Nothing is hidden: **Apply anyway** keeps it.
- 🧭 **Tabs in the order of a job hunt,** each with its own icon.

![Quick triage on made-up data: one job shown large, with pay, where, fit and gaps, people you know and must-haves, keyboard keys Q, S and U beside it, and Pip saying "6 to sort. Q queues, S skips!"](/assets/img/posts/meet-jobwatch-triage-light-shot.webp){: .light .shadow .rounded-10 width="1600" height="1000" }
![Quick triage on made-up data: one job shown large, with pay, where, fit and gaps, people you know and must-haves, keyboard keys Q, S and U beside it, and Pip saying "6 to sort. Q queues, S skips!"](/assets/img/posts/meet-jobwatch-triage-dark-shot.webp){: .dark .shadow .rounded-10 width="1600" height="1000" }
_Quick triage: one job at a time, decided from the keyboard._

![The Insights tab on made-up data: tiles for applications sent, heard back, reached a person, rejected unseen, still open and median days to a rejection, a "what this suggests" list, and a funnel from applied to offer](/assets/img/posts/meet-jobwatch-insights-light-shot.webp){: .light .shadow .rounded-10 width="1600" height="1000" }
![The Insights tab on made-up data: tiles for applications sent, heard back, reached a person, rejected unseen, still open and median days to a rejection, a "what this suggests" list, and a funnel from applied to offer](/assets/img/posts/meet-jobwatch-insights-dark-shot.webp){: .dark .shadow .rounded-10 width="1600" height="1000" }
_Insights, on a made-up history of applications._

Also there: the **Prepare** dialog, where nothing starts until you press a button
in it, and a cover letter check that traces every claim to a line of your resume
or stories and flags the ones that don't hold up. This release also has security
fixes, so updating is recommended.

## 🔒 What stays on your computer

Your watchlist, your applications, your notes and your resume stay on your
computer. The exception is what you choose to send to an AI model. If you pick a
cloud model, such as the Claude API or Antigravity, for fit scores, chat or
drafts, it gets what that task needs: the posting and your resume, and for
drafted answers the form's question, your stories and up to three related earlier
answers (never ones about pay, work authorization, self-identification, consent
or background checks). A model running on your own machine sends nothing
anywhere.

jobwatch itself goes online to read public pages: the job boards and careers
sites of the companies you watch, and a company's home page for its logo. It
follows robots.txt, and the app itself doesn't open LinkedIn or Indeed pages
(apart from the tracking links in Indeed's alert emails). The browser extension
can copy a page you have open there, and a setting that is off until you turn it
on has it read postings slowly in your own browser, with a risk note first. If you
turn them on, jobwatch also reads pay pages such as Levels.fyi, public H-1B wage
filings, the links in your job-alert emails, and your own mail account for those
emails. It has no usage tracking.

## 🧱 Limits

- It reads the board systems listed in the README. A company on any other system
  isn't watched; add its jobs through job-alert emails, a link or pasted text.
- Fit scores are an AI model's judgment, checked against your resume's text, not
  against how a recruiter will read it.
- Drafts can be wrong. Read each one before you submit.
- Earlier answers are matched by the words two questions share, so a differently
  worded question can be missed.
- The AI rules look for known English wordings. A line phrased another way can
  slip past, so read the form yourself.
- Forms differ. Some fields will be left for you.
- It finds, ranks and tracks. The applying is yours.

## 📚 Read more

Two earlier posts go under the hood:

- [Rules a Job-Board Watcher Can't Configure Away](/posts/jobwatch-source-rules/):
  how jobwatch reads other people's sites, with the careful behavior written into
  code and tests.
- [Scoring Job Fit on a Laptop](/posts/jobwatch-local-fit-scores/): how the fit
  score works, and how a small check picked the model that runs on your own
  machine.

And one more thing: **meet Pip**, the page's little bird, named for the first
crack a hatching chick makes in its egg (it "pips"). Fitting for breaking into a
new job, and for something you can `pip install`.

```bash
uv tool install jobwatch
jobwatch ui
```

- **Home page:** [vinayvobbili.github.io/jobwatch](https://vinayvobbili.github.io/jobwatch/)
- **Source:** [github.com/vinayvobbili/jobwatch](https://github.com/vinayvobbili/jobwatch) (MIT licensed)
- **PyPI:** [pypi.org/project/jobwatch](https://pypi.org/project/jobwatch/)
- **Short videos:** seven tutorials of two minutes or less, in the [README](https://github.com/vinayvobbili/jobwatch#tutorials)
