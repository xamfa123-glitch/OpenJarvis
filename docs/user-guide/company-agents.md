# Company Agents

OpenJarvis ships a team of twelve persistent agents that help run a small
company, one per department, plus a **Chief of Staff** that reads their
reports and writes one daily brief for you.

Every agent works the same way:

- It runs on a schedule (or on demand), reads the data you give it, and writes a
  report to `company/reports/<department>/latest.md`.
- It **never acts externally on its own.** Emails to customers, social posts,
  purchase orders, offers, access removals and anything involving money are
  queued with `queue_action` for your approval (`low`, `medium`, or `high` tier).
- It only reports numbers it read from a file, tool, or memory, and lists
  anything missing under **Data needed**.
- Anything that needs your decision goes at the top under **Decisions needed**.

## The team

| Agent | Template ID | Default schedule | What it does |
|---|---|---|---|
| 🧭 Chief of Staff | `company_chief_of_staff` | Weekdays 10:30 | Reads every department report, lists pending approvals and today's meetings, follows up with stale agents, writes the company brief |
| 💰 Finance Controller | `company_finance` | Mondays 07:00 | Cash, burn, runway, budget variance, overdue invoices, unusual spend |
| 📈 Sales Pipeline Manager | `company_sales` | Weekdays 09:00 | Pipeline by stage, stalled deals, follow-up drafts, progress to quota |
| 📣 Marketing Strategist | `company_marketing` | Mondays 10:00 | Weekly content calendar, channel performance, post drafts |
| 🎧 Customer Support Lead | `company_support` | Every 30 min | Triages support channels, drafts replies, tracks recurring issues |
| 🧑‍🤝‍🧑 People & HR Partner | `company_people` | Mon & Thu 09:00 | Hiring pipeline, onboarding checklists, time off, policy questions |
| ⚙️ Operations Manager | `company_operations` | Weekdays 08:00 | Inventory, fulfilment delays, vendor renewals, process checklist |
| ⚖️ Legal & Compliance Officer | `company_legal` | Tuesdays 09:00 | Contract risk summaries, compliance calendar, questions for counsel (not legal advice) |
| 🧩 Product Manager | `company_product` | Wednesdays 11:00 | Turns support, sales, and competitor signals into a scored roadmap update |
| 🔭 Competitive Intelligence Analyst | `company_competitive_intel` | Weekdays 07:00 | Competitor launches, pricing, funding, and hiring, with sources |
| 🗓️ Meeting Secretary | `company_meeting_secretary` | Hourly | Agendas for upcoming meetings; decisions and action items from notes or recordings |
| 🛡️ IT & Security Admin | `company_it_security` | Fridays 09:00 | Access review, unused subscriptions, security advisories, backup checks |

The department agents that report daily run before the Chief of Staff, so its
brief includes their output.

## Create the team

```bash
jarvis agents company \
  --instruction "Acme Bikes: we sell e-bikes online in the UK, 8 staff. Q1 goals: 20% revenue growth, launch the cargo model, cut support response time to 4h." \
  --timezone Europe/London
```

- `--only finance --only sales` creates just those departments. Re-running the
  command skips agents that already exist, so you can add departments later.
- `--manual` creates them without schedules.
- Leave out `--instruction` and you will be prompted for it.

Then start the scheduler with `jarvis serve`, or run one agent now:

```bash
jarvis agents list
jarvis agents run <agent-id>
```

You can also create any single department from the desktop app's agent
templates, or with `jarvis agents create --name "Finance" --template company_finance`.

## Give the agents data

Agents read and write relative paths inside the file sandbox: the first
directory in `[security] allowed_dirs` in `~/.openjarvis/config.toml`. Put
your exports in these folders:

| Folder | Used by | Examples |
|---|---|---|
| `company/data/finance/` | Finance | Ledger or bank CSV exports, invoice PDFs |
| `company/data/sales/pipeline.csv` | Sales | CRM export with stage, value, close date, last activity |
| `company/data/marketing/` | Marketing | Analytics and email/social performance exports |
| `company/data/people/` | People & HR | Hiring tracker, handbook |
| `company/data/operations/` | Operations | Orders, inventory, vendor list, SLAs |
| `company/data/legal/inbox/` | Legal | New contracts (PDF) |
| `company/data/product/` | Product | `roadmap.md`, feedback exports |
| `company/data/it/` | IT & Security | SaaS list with seats and cost, user and device lists |
| `company/meetings/inbox/` | Meeting Secretary | Meeting notes or audio recordings |

Agents keep durable notes in memory under `company:<department>:…` keys, such
as `company:finance:budget`, `company:sales:targets`, or
`company:competitive_intel:watchlist`. Tell an agent these once, with
`jarvis agents ask <agent-id> "<message>"`, and it stores them.

Connect channels (Slack, email, and others; see
[Channels & Connectors](channels-and-connectors.md)) for Support and the
Chief of Staff, and a calendar connector for the Meeting Secretary.

## Approve actions

Everything an agent wants to send or change is waiting in the approval queue.
The Chief of Staff lists pending approvals in its daily brief. With
`jarvis serve` running, list them at `GET /v1/approvals/pending` and decide
each one with `POST /v1/approvals/<id>/approve` or `POST /v1/approvals/<id>/deny`.
