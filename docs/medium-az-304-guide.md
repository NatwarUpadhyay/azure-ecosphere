# AZ-304 in 2027: what still counts, the real path (AZ-104 + AZ-305), and free labs to practice

*Draft for Medium. Add your own screenshots and story where marked.*

If you searched for "how to pass AZ-304" and the study pages look old, there is
a reason.

**Microsoft retired AZ-304: Microsoft Azure Architect Design on 31 March 2022.**
Its replacement is **AZ-305: Designing Microsoft Azure Infrastructure
Solutions**. AZ-303 and AZ-304 were both retired, and AZ-305 is the only
architect exam on the path today.

I took this exam myself. On **2 January 2027** I passed **AZ-305** and earned
**Microsoft Certified: Azure Solutions Architect Expert**. It is my **second
Microsoft Expert-level certification**. The first was **Microsoft Certified:
Agentic AI Business Solutions Architect Expert** (August 2026). Before that I
earned **AZ-104** (June 2026) and **Azure AI Engineer Associate** (March 2026).

Here is the honest lesson: **understanding at the architect level was not
enough.** Designing AI agents and systems at architecture level taught me the
shape of a solution. Passing AZ-305 made me dig deep into the cloud itself:
storage redundancy, residency, identity without secrets, cost caps, networking,
and business continuity. I built the free labs in this post while I studied.

This post explains what to take now, what you need before you book, what the
exam tests, a six-week study plan, and the free local lab stack you can run to
practice the design decisions. All exam facts below come from Microsoft Learn
(checked January 2027). Always re-check the official pages before you pay for
an exam slot.

## 1. Prerequisites: AZ-104 is required, AZ-204 is not

The credential is **Microsoft Certified: Azure Solutions Architect Expert**.
To earn it, Microsoft requires:

- **AZ-305** (the exam), and
- **Microsoft Certified: Azure Administrator Associate** (the certification you
  get from **AZ-104**).

You can sit the two exams in either order, but the Expert credential is awarded
only after you hold both. So the practical path is:

1. **AZ-104** first (or already hold it).
2. **AZ-305** next.

Where does **AZ-204** (Azure Developer Associate) fit? It is **not a
prerequisite** for the architect path. It is useful if you build the applications
that run on the architecture, because it covers app service, storage, messaging,
and identity from the developer side. If you already have AZ-204, you have a
strong head start on the data and identity parts of AZ-305. If not, you do not
need to take it before AZ-305.

Official sources:

- [Exam AZ-304 page](https://learn.microsoft.com/en-us/credentials/certifications/exams/az-304)
  (shows the retirement date and the pointer to the current certification)
- [Exam AZ-305 page](https://learn.microsoft.com/en-us/credentials/certifications/exams/az-305)
- [Microsoft Certified: Azure Solutions Architect Expert](https://learn.microsoft.com/en-us/credentials/certifications/azure-solutions-architect/)
- [Study guide for AZ-305](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305)

## 2. What the exam tests

AZ-305 measures four design areas. The weights on the official study guide:

| Domain | Weight |
| --- | --- |
| Design identity, governance, and monitoring solutions | 25–30% |
| Design data storage solutions | 20–25% |
| Design business continuity solutions | 15–20% |
| Design infrastructure solutions | 30–35% |

The old AZ-304 skills (monitoring, identity and security, data storage, business
continuity, infrastructure) map into these domains. If you studied for AZ-304
before, you are not starting from zero. You do need to practice **design
choices**, not just product facts: pick the right SKU, the right redundancy, the
right identity path, and the right cost trade-off, then explain why the other
options fail.

## 3. A six-week study plan

**Week 1: Close AZ-104 gaps.** If you hold AZ-104, review the weak areas: virtual
networking, storage accounts, RBAC, and monitoring. If you do not, start the
AZ-104 learning path first. The architect exam assumes you can administer what
you design.

**Week 2: Identity, governance, and monitoring (25–30%).** Entra ID, managed
identity, RBAC, Azure Policy, Key Vault, Log Analytics, Application Insights,
alerts, and cost controls. Practice question to ask for every design: "Where do
the credentials live, and who can read them?"

**Week 3: Data storage (20–25%).** Azure SQL options, Cosmos DB partitions and
consistency, Blob tiers, Azure Files, Data Lake Storage, caching, and search.
For each data type, write the access pattern, the consistency need, and the
retention rule before you pick a service.

**Week 4: Business continuity (15–20%).** RPO, RTO, backup, zone redundancy,
geo-redundancy, paired regions, and failover. Learn the difference between LRS,
ZRS, GRS, and GZRS, and when the extra cost is not justified.

**Week 5: Infrastructure (30–35%).** Compute options, containers, App Service,
Functions, networking, private endpoints, Front Door, API Management, load
balancing, and deployment with Bicep or Terraform. Practice drawing one request
path from the user to the data store.

**Week 6: Practice and design drills.** Take practice questions, time yourself,
and write short design notes for each wrong answer. Say out loud why the second
best option was wrong. Then run the labs below and redo the ones you miss.

Tip: keep a one-page decision record per design choice: context, options,
decision, why, and the cost or risk trade-off. That habit is exactly what the
case-study questions test.

## 4. Free hands-on labs you can run locally

Reading is not enough for a design exam. You need to see a design fail and fix
it. I built a free, open-source, local lab stack called **Ecosphere**. It runs
on your machine with **no Azure account and no Azure cost**. It is MIT licensed.

**Repository:** https://github.com/NatwarUpadhyay/azure-ecosphere

Run it:

```bash
git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git
cd azure-ecosphere/src/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000` and go to the **Learn & labs** tab. (On Windows use
`.venv\Scripts\activate`.) The full guide is in
[docs/learning-labs.md](https://github.com/NatwarUpadhyay/azure-ecosphere/blob/main/docs/learning-labs.md).

### Five hands-on labs (checked against real local state)

| Lab | Exam domain | What you do |
| --- | --- | --- |
| L01 Remember, then recall | Data storage | Send a fact, start a new session, recall it. |
| L02 Supersede a stale value | Data storage | Write the same key again and watch the old value leave recall. |
| L03 Verify the audit chain | Identity, governance, monitoring | Do an action, then verify the SHA-256 audit hash chain. |
| L04 Refuse a secret | Identity, governance, monitoring | Try to store a password. The API returns 422, stores nothing, and audits the refusal. |
| L05 Plan, then approve with a second user | Identity, governance, monitoring | Build a plan and approve it as a different user. One person cannot approve their own plan. |

### Five design drills

| Lab | Exam domain | Design question |
| --- | --- | --- |
| L06 Pick storage for a zone failure | Business continuity | LRS, ZRS, GRS, or GZRS when one zone fails in one region? |
| L07 Keep EU data in the EU | Infrastructure | Which primary region fits an EU residency promise? |
| L08 Identity without secrets | Identity, governance, monitoring | Managed identity, connection strings, shared keys, or a stored secret? |
| L09 Cap cost for a public demo | Identity, governance, monitoring | Which control set stops a loop or a hostile caller from spending the budget? |
| L10 Right-size a pilot on a budget | Infrastructure | Which setup is cheapest when no zone or region failure must be survived? |

Each lab returns a score and feedback that explains why the best option fits
and why the others fail. The answer key stays on the server.

The same tab also has **five AZ-104 prerequisite labs** (L11–L15) for identity
and governance, storage, compute, networking, and monitoring, plus a
**weak-area tracker** (`GET /v1/learn/progress`). The tracker lists the domains
where you tried a lab but have not passed every lab yet, and it names the next
lab to try.

## 5. Practice the sales conversation too

Architecture questions and customer conversations overlap. The same repo has a
**setup simulator** in the **Learn & labs** tab. Pick a scenario and it returns:

- **Vulnerabilities and gaps** in the setup, with severity and a fix. Examples:
  public data access, no gateway so the API trusts client headers, a region
  outside the residency area, no purge job, no turn limit, LRS storage for a
  zone-failure requirement.
- **Better alternative settings**, field by field, with a reason.
- **Approximate cost change**, from stated unit assumptions. The screen marks
  it clearly as a model, not an Azure quote.
- **A short sales summary** you can use to explain the risks, the better design,
  and the cost trade-off.

Try the `startup-pilot` scenario: it finds 8 gaps, 4 of them high severity. Then
try `over-provisioned`: it finds 3 low findings and a modeled saving of $155 per
month. This is good practice for the "recommend a solution and justify it"
style of question, and for real customer calls.

Honest limits: this is a local deterministic model. It does not call Azure, run
a security scan, or check live prices. Treat the cost output as a planning
starting point and replace the assumptions with real invoice data.

## 6. What I would do this week

1. Confirm the current rules on the Microsoft Learn AZ-305 and certification
   pages.
2. Book AZ-104 first if you do not hold it.
3. Start the six-week plan above and keep a decision log.
4. Clone the repo, run the local stack, and finish all seventeen labs. Try the
   two AZ-305 case studies and the 15-minute timed mock. Re-run the ones you
   miss.
5. Try the `startup-pilot` and `over-provisioned` scenarios and explain each
   finding out loud as if it were a case-study answer.

**What worked for me:** do not stop at knowing the right answer. Say out loud
why every other option fails. The exam asks for design choices with reasons.
That is also why I added the case studies and the timed mock to the repo: they
ask for a decision on a whole scenario, not one fact.

You do not need a big cloud budget to learn architecture. You need a safe place
to make a design choice, see the result, and understand the trade-off.

*If this helped, the repo is open source and feedback is welcome:*
https://github.com/NatwarUpadhyay/azure-ecosphere

*Disclaimer: I am not affiliated with Microsoft. Exam names, dates, and weights
come from public Microsoft Learn pages and can change. Verify before you book.*
