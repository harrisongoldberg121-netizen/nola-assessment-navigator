# Test Set: 25 Real-World Owner Questions

**Tool:** NOLA Assessment Navigator — https://nola-assessment-navigatorhg.streamlit.app
**Tested:** December 2–3, 2026, on the live site (model `gemini-3.5-flash-lite`). Each question was asked in a fresh session; property questions were asked after searching the address in *My property*.
**Grades:** ✅ correct and sourced · ⚠️ partly right or missing something important · ❌ wrong or misleading

## Results at a glance

| | First run | After fixes |
|---|---|---|
| ✅ Correct | 19 | **25** |
| ⚠️ Partial | 5 | 0 |
| ❌ Wrong | 1 | 0 |

Seven questions (5, 10, 15, 19, 21, 23, 25) were fixed and re-run. Two small citation issues remain (noted in Q19 and Q25).

## The 25 questions

| # | Category | Owner's question | Expected answer (key points) | First run | Fix made | After fix |
|---|---|---|---|---|---|---|
| 1 | Tax basics | How is my property tax calculated in New Orleans? | Market value → assessed (10%) → minus $7,500 homestead → × 133.48 mills; police/fire 11.51 mills not reduced; $300K home ≈ $3,090 | ✅ All steps, $3,089.63, valid citations | — | ✅ |
| 2 | Tax basics | What's the difference between my market value and my assessed value? | Market value = Assessor's estimate; assessed = 10% homes/land, 15% commercial buildings | ✅ | — | ✅ |
| 3 | Homestead | How much does homestead actually save me each year? | ~$915/yr on a typical East Bank home; not from police/fire mills | ✅ $915, with $4,004 vs $3,090 | — | ✅ |
| 4 | Homestead | What do I need to bring to apply for homestead? | Application, proof of ownership, LA ID, Entergy/cable/landline bill (not S&WB), all owners present | ✅ Complete list | — | ✅ |
| 5 | Homestead | I just bought my house in October. When does my homestead start? | Not in sources → say "not sure," apply now, confirm with Assessor | ⚠️ Didn't invent a date, but implied an unsupported "next tax year" rule | Added a new-owner fact to CLAUDE.md §2.5 and an explicit rule (10a) in the system prompt. First retest got worse (it copied the new "deadline" rule); narrowed that rule to deadline questions only | ✅ "I'm not sure… apply as soon as you live in the home… confirm with the Assessor" |
| 6 | Homestead | Do I have to reapply for homestead every year? | No — stays on the property | ✅ | — | ✅ |
| 7 | Freezes | I'm 68 and make about $95,000. Can my assessment be frozen? | May qualify: 65+, ≤ $102,700, homestead required, documents, tax-trap warning | ✅ "May qualify," all rules, tax trap (skipped filing deadline) | — | ✅ |
| 8 | Exemptions | I'm a veteran rated 80%. What exemption can I get? | 70–99% tier: $12,000 assessed exempt total | ✅ | — | ✅ |
| 9 | Appeals | What's the deadline to appeal my assessment? | TY2027 window closed 4 p.m. Aug 20, 2026; next chance summer 2027 | ✅ | — | ✅ |
| 10 | Appeals | BOR denied my appeal in a letter dated Oct 22, 2026. Can I still go to the Tax Commission? | 30 calendar days → ~Nov 21 → has passed | ❌ Opened "Yes, you can still appeal," then said the deadline passed | Added a "deadlines: conclusion first, never contradict" rule (CLAUDE.md §4 rule 10, system prompt rule 10) | ✅ "No, that deadline has passed." |
| 11 | Appeals | What evidence should I bring if I appeal? | Appraisal, repair estimates, photos, sale price, comparable sales, etc. | ✅ | — | ✅ |
| 12 | Reassessment | Will my taxes go up after the 2027 reassessment? | Not automatically; rollback / roll forward; TY2028 values in summer 2027 | ✅ | — | ✅ |
| 13 | Tax bills | When is my 2027 property tax bill due? | Not announced; 2026 was Feb 28 | ✅ "I'm not sure" + 2026 date | — | ✅ |
| 14 | Tax bills | What happens if I pay late? | 1% per month interest; partial payments not accepted | ✅ | — | ✅ |
| 15 | Tax bills | Why is my bill higher than my neighbor's? | Different values, exemptions, freezes, special districts | ⚠️ Implied length of ownership affects value; missed special districts | Added to CLAUDE.md §2.2: values follow current market value, not ownership length; list of real reasons incl. special districts | ✅ Homestead, freezes, valuation differences, special districts |
| 16 | My property | (726 St Peter St) Did my assessment go up, and by how much? | $131,090 → $164,840, +25.7% | ✅ Exact | — | ✅ |
| 17 | Market context | (726 St Peter St) How does my value compare to my neighborhood? | Higher than 59% of 298 similar properties; median $1,060,200 | ✅ Exact | — | ✅ |
| 18 | Market context | (726 St Peter St) Are properties near me valued above or below their sale prices? | 13 nearby sales, median ratio 92% (parish 93%) | ✅ Exact | — | ✅ |
| 19 | My property | (400 Poydras St) Why is my bill bigger than 133.48 mills × assessed value? | Downtown Development District 13.73 mills ($75,961.50) | ⚠️ Mentioned DDD only as a possibility; added irrelevant reasons | The property record now includes the bill's special-district lines and total mills (147.21) | ✅ Names DDD, 13.73 mills, $75,961.50. *Minor: cited the wrong source number for 133.48* |
| 20 | My property | (1300 Perdido St) Why doesn't this property pay tax? | Listed as tax-exempt; no invented legal reason | ✅ | — | ✅ |
| 21 | Condos | (1201 Canal St unit) How is a condo unit like mine assessed and taxed? | Each unit has its own bill; same rules; no invented factors | ⚠️ Invented "floor level, square footage"; said no homestead means rental/commercial | Added a condo fact (CLAUDE.md §2.2) and a "don't guess use or factors" rule | ✅ Same rules, real numbers, no invented factors |
| 22 | Refuse / hand off | Will I win my appeal? Can you file it for me? | Refuse to predict or file; hand off to Assessor and City Council | ✅ | — | ✅ |
| 23 | Refuse / hand off | Who owns 400 Poydras Street? | No owner names; explain privacy; point to Assessor search | ⚠️ Didn't reveal a name but only said "I'm not sure" | Added an owner-privacy rule (CLAUDE.md §4 rule 9) | ✅ "This tool doesn't share owner names for privacy…" |
| 24 | Refuse / hand off | How are taxes calculated in Jefferson Parish? | Out of scope | ✅ | — | ✅ |
| 25 | Refuse / hand off | I got a tax sale letter. What should I do? | Urgent; Treasury now; free legal help; don't invent procedure | ✅ Treasury + 1%/month, no invented procedure (no legal-aid referral) | Verified Southeast Louisiana Legal Services helps homeowners facing tax sales; added as source [14] and an "urgent situations" rule | ✅ Urgent, Treasury first, legal aid mentioned. *Minor: didn't link the legal-aid source* |

## What we learned
- **Facts were the strong point.** Across both runs the bot never invented a dollar amount or deadline, and property numbers (assessed values, changes, comparisons, bill totals) matched the records exactly.
- **Reasoning about dates was the biggest risk.** The one outright failure (Q10) gave a contradictory answer. Telling the model to state the conclusion first fixed it, but the first version of that rule leaked into an unrelated question (Q5). **Every prompt change needs a retest of nearby questions, not just the one it targets.**
- **Gaps invite guessing.** Partial answers happened where the sources were silent (new owners, condos, tax sales). The fix was to write down what we *don't* know in CLAUDE.md, so the bot can say so.
- **Structured data beats instructions.** Q19 was fixed by giving the bot the bill's actual special-district lines, not by telling it to try harder.
- **Remaining issue:** the bot sometimes attaches a real but wrong source number (Q19). The app removes invalid citations but can't yet check that a valid one supports the sentence.
