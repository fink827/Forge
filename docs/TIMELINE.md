# Timeline: SLAY HACKS and the other hackathons (from 2026-12-04)

FORGE's main event is SLAY HACKS 2026; Devpost closes it **Fri Dec 25, 2026, 5:00 PM EST**
([`HACKATHON_RULES.md`](HACKATHON_RULES.md)). A survey of every open or upcoming Devpost hackathon
on 2026-12-04 (111 events) found four more whose rules accept a project started on Nov 7, 2026
and that suit FORGE, plus two optional ones that would need a new piece. This page is the
calendar for all of them and what each one asks for. Times are Eastern. Devpost pages change:
re-read each event's page and rules before entering.

## Ground rules

- **SLAY HACKS comes first.** Work for another event reaches `main` or the website only if it
  also makes FORGE better, passes both full suites, and lands before Dec 25. Otherwise it waits on
  its own branch.
- **Freeze from Dec 25, 5:00 PM to Dec 30, 5:00 PM** (SLAY HACKS deadline to the end of its
  judging): no merges into `main`, no redeploys. The judges see the state that was submitted.
- **Brief 07** ([`briefs/matthew-07-design-agent.md`](briefs/matthew-07-design-agent.md)) is the
  one large addition before Dec 25. Nothing below competes with it for the Mac before then.
- **The website stays up** until the last judging that uses it: at least **Jan 19**, and into
  February if the Twilio or PICO entries call it. Only then delete the VM `forge` and the static
  address `forge-ip` (the Google Cloud trial runs about 90 days from sign-up; check the console).
- **One honest description everywhere** ([`DEVPOST.md`](DEVPOST.md)): FORGE was started on
  Nov 7, 2026 and built by Matthew with Claude Code; its limits are stated; deterministic code is
  never called AI. Each event's extra questions are listed below.

## Calendar

| When (ET) | What | Who |
|---|---|---|
| Before Mon Dec 7 | SLAY HACKS: a complete entry in on Devpost (editable until Dec 25) | Matthew |
| **Thu Dec 10, 11:45 PM** | **AI OpenBuild** closes: enter FORGE | Matthew; Claude drafts the extra text |
| Dec 5 (done) | Brief 07 phases 1–4: MCP tools, benchmark, providers, runs, evidence. All on `main` and deployed on Dec 5; left over: re-measure after the `part_type` tool fix, Matthew's video shots 7b/7c | sessions |
| Fri Dec 18 | A 3:00 cut of the video (for Arbiter and GenHacks) | Claude edits, Matthew approves |
| **Sun Dec 20, 9:00 PM PST (Mon Dec 21, 12:00 AM ET)** | **Arbiter Hacks V1** closes (General track) | Matthew |
| **Fri Dec 25, 5:00 PM** | **SLAY HACKS** closes; last edits before it; freeze starts | Matthew |
| **Sat Dec 26, 5:00 PM** | **GenHacks** closes | Matthew |
| Dec 26–30 | SLAY HACKS judging, freeze. The agentic website is built on its branch | a session |
| Wed Dec 30, 5:00 PM | Freeze ends | |
| Dec 31 – Jan 3 | Agentic website merged and deployed (`DEPLOY_VM.md` step 4, then recreate Caddy) | a session |
| By Sat Jan 9 | Video under 2 minutes, Matthew on camera explaining the agentic website | Matthew |
| **Mon Jan 11, 11:00 AM** | **Open Agentic Web Challenge** closes | Matthew |
| Mon Jan 11 | Decide on the optional entries (Twilio, PICO) | Matthew |
| Jan 11–18 | Open Agentic Web judging: the site must be up | |
| Mon Jan 25, 8:00 PM | Twilio Voice AI Hackathon closes (optional) | |
| Mon Feb 1, 3:00 PM | PICO Space Program closes (optional) | |

## The events

### AI OpenBuild: Thu Dec 10, 11:45 PM

[ai-openbuild.devpost.com](https://ai-openbuild.devpost.com/). Students, solo allowed, build and
submit Nov 5 – Dec 10 (FORGE started inside that window). AI must play a meaningful role; judged on
AI integration and technical execution (30 %), originality and problem framing (25 %), usefulness
and UX (25 %), testing and communication (20 %).

- [ ] Enter the Devpost project with the SLAY HACKS text.
- [ ] Add what this event asks for beyond it: representative inputs and outputs of the AI (the
      recorded MCP run in `docs/evidence/mcp/`, and brief 07's transcripts if they exist by then);
      at least one failure case and how the main feature was tested (`DEVPOST.md` §4); the stack,
      model providers, open-source components and AI assistance (Credits and Team); one sentence
      that all of FORGE was built inside the event's window.
- [ ] Video: no length limit is stated ("a short video or visual walkthrough"), so the SLAY HACKS video.

### Arbiter Hacks V1, General track: Mon Dec 21, 12:00 AM (Sun Dec 20, 9:00 PM PST)

[arbiter-hacks-v1.devpost.com](https://arbiter-hacks-v1.devpost.com/). Students 13+, solo allowed,
one submission to one track; the event opened Oct 20. General track: technical execution 35 %,
innovation and originality 25 %, completeness and polish 25 %, presentation and demo clarity 15 %.
A missing repository or video makes an entry ineligible.

- [ ] The 3:00 cut of the video (the limit is 2–3 minutes), on YouTube or Vimeo.
- [ ] Enter with the public repository and a description of what it does, how it was built and
      what's next (`DEVPOST.md` has all three).

### GenHacks: Sat Dec 26, 5:00 PM

[genhacks-open.devpost.com](https://genhacks-open.devpost.com/). Students 13+, solo allowed;
projects must be started after Nov 1, 5:00 PM ET (FORGE: Nov 7), and open-source libraries, APIs
and AI tools must be listed. Judged equally on impact, technical execution (including how much was
built during the event), creativity and presentation.

- [ ] Enter after the SLAY HACKS text is final, with the 3:00 cut (limit 3 minutes, YouTube or Vimeo,
      embedding on), the code link and the track **AI, Agentic Systems, Cybersecurity, and Dev Tools**.

### Open Agentic Web Challenge (Cognizant): Mon Jan 11, 11:00 AM

[cognizant-agenticweb.devpost.com](https://cognizant-agenticweb.devpost.com/). Anyone above the age
of majority. A project that existed before Nov 11 must have been significantly updated since, and
the entry must say how.

What it asks for: a public website that follows the open agentic web specification
([github.com/cognizant-ai-labs/agentic-web](https://github.com/cognizant-ai-labs/agentic-web)): a
published `agent-manifest.json` and network definition, a browser runtime that runs the agent
network, a chat interface, and a place where the **visitor** picks the model and key, so the site
never pays for model calls. Agent networks can call MCP tools. Also: a description, screenshots,
and a public YouTube video **under 2 minutes** showing it in a browser, with Matthew explaining it
(not an AI voice).

Plan:

- [ ] Branch `matthew/agentic-web` from `main`: brief 07's MCP tools (phase 1) and providers
      (phase 3) have been on `main` since 2026-12-05 (`49da0b7`), so this can start; its own worktree and ports (8400/3400). Start no earlier than that, and
      not while the brief 07 sessions are using the Mac.
- [ ] Build it as an addition beside the existing app, so nothing a SLAY HACKS judge sees changes:
      an agent network whose tools are FORGE's own `/api/mcp`, driven by the visitor's model.
      Follow the spec's consent and fail-closed rules; show writes before they run.
- [ ] Tests for the published files (schema, CORS) and the new UI; both full suites.
- [ ] Merge and deploy after the freeze (Dec 31 – Jan 3). Record the video by Jan 9.

### Optional: Twilio Voice AI Hackathon: Mon Jan 25, 8:00 PM

[twilio.devpost.com](https://twilio.devpost.com/). An existing project must have been significantly
modified since Dec 1. A real-time phone voice agent built on Twilio Conversation Relay or Agent
Connect: "call FORGE, describe a part, get the link by text". Needs a model (a free key of the kind
brief 07 adds) and a Twilio trial account (free, no card, 30 days; a trial number reaches only
verified phones). Public repository with an open-source licence; video under 3 minutes.

### Optional: PICO Space Program: Mon Feb 1, 3:00 PM (12:00 PM PST)

[pico-space-program.devpost.com](https://pico-space-program.devpost.com/). 18+, US eligible. A new
spatial app for PICO (Kotlin with the PICO Spatial SDK, or Unity), tested in the free emulator: a
part appears at real size on your desk, coloured by its stress, with FORGE's backend doing the
CAD. A new stack and weeks of work. Installable APK, repository with a licence, video under 3
minutes on the emulator.

## Not entering

The other open or upcoming Devpost events on 2026-12-04 require the code to be written inside
their own dates (FORGE started Nov 7), are only for under-18s or high-school students, require a
team of two or more, require a sponsor's platform, or have themes FORGE doesn't serve.
