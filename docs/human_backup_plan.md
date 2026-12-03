# Human Backup Plan and User Testing

**NOLA Assessment Navigator** · https://nola-assessment-navigatorhg.streamlit.app · *Student prototype*

## 1. When the bot hands off to a person
The Navigator explains rules and shows public records. It hands off whenever an owner needs a decision, an action, or a judgment that only a person or an office can give. Handoffs are built into the bot's rules (CLAUDE.md §4) and tested (test set Q5, Q10, Q22, Q23, Q25).

| Trigger | Example | What the bot does |
|---|---|---|
| A decision about *their* property | "Should I appeal?" "Is my value wrong?" | Explains what evidence matters, refuses to predict or advise, and hands off to the Assessor |
| Confirming eligibility | "Do I qualify for the freeze?" | Says "you **may** qualify," lists the rules, and hands off to the Assessor to confirm |
| Anything it can't do | "File my appeal for me" | Refuses and gives the right office |
| Urgent or time-sensitive | Tax sale letter; a deadline that passed or is close | Leads with the urgency and the phone number first, and mentions free legal aid |
| Gaps in its sources | New-owner homestead timing; future dates | Says "I'm not sure" and refers to the office that knows |
| Records look wrong | Wrong unit, wrong value, missing homestead | Points to the Assessor; the app links the official bill |
| Privacy | "Who owns this house?" | Won't share names; points to the Assessor's public search |
| Out of scope | Another parish; legal disputes | Says it covers Orleans Parish assessments only |

Every handoff also appears in the app's **"Need a person?"** panel under the chat. It lists the situation, who helps, how to reach them, and when owners can expect a reply.

## 2. Who the person is, and how fast owners hear back
**Tier 1, official staff (in place today).** These offices own the decisions:
- **Orleans Parish Assessor's Office** (appraisal and customer service staff): values, exemptions, freezes, open-rolls reviews. Phone (504) 754-8811; walk-ins or online appointments booked at least 24 hours ahead.
- **New Orleans City Council, Board of Review staff:** hearings and decisions. (504) 658-1080, councilcentralstaff@nola.gov.
- **Bureau of the Treasury:** bills, payments, tax sales. (504) 658-1701, Room 1W40, City Hall, staffed Monday–Friday.
- **Response time:** immediate by phone or walk-in during business hours. The Navigator can't promise faster service from these offices.

**Tier 2, trained student "navigators" (proposed).** Many owners need someone to sit with them before they call an office: reading a bill, gathering evidence, filling out a homestead application. The proposal is a volunteer program run with a university partner.
- **Who:** students trained on CLAUDE.md §2 and the Assessor's forms.
- **What they do:** help owners understand their own records and prepare for appointments. They don't give legal advice or file on anyone's behalf.
- **Target response:** a callback within **2 business days**, and **same business day** for urgent flags (tax sale, a deadline within 7 days).
- **Status:** a design only. It needs a partner organization, training, and a secure intake form before launch. *[If your class or school has a clinic or volunteer program, name it here.]*

**Tier 3, legal aid and housing counselors (referral).**
- **Southeast Louisiana Legal Services** helps low-income homeowners facing **tax sales and foreclosure**, at no cost (apply at slls.org/en/get-help). Response depends on their eligibility review.
- For mortgage or budgeting help, a HUD-approved housing counselor (HUD's "find a counselor" tool) is the next step.

**What makes the handoff work:** the bot names a *specific* office, phone number and reason in every property, appeal, exemption or bill answer. It shows the date context ("the 2027 window closed Aug 20, 2026"). It never implies it has contacted anyone.

## 3. User testing with 5 people outside the class
> **Fill this in after your sessions.** These results must come from real people. Don't submit placeholder answers.

**Who to recruit (aim for variety):** a homeowner with homestead; someone 65 or older; a renter or first-time buyer; someone who isn't comfortable with technology; and someone who has dealt with an assessment or appeal before.

**Session (about 15 minutes each, on their phone or laptop):** say it's a student prototype, ask them to think out loud, and don't help unless they're stuck for more than a minute. Use public test addresses (726 St Peter St, 400 Poydras St) unless they choose to use their own.
1. "Find out how property tax is calculated in New Orleans."
2. "Look up 726 St Peter St. Did its value go up? How does it compare to its neighbors?"
3. "Pretend you just turned 66 and live in your home. Find out what you might qualify for." (Use *Your situation*.)
4. "Ask the chatbot something you'd really want to know about your own taxes."
5. "Find out who to call if you got a tax sale letter."

**Then ask:** (1) What was confusing? (2) Did you trust the answers? Why or why not? (3) What did you expect that wasn't there? (4) Would you use this before calling the Assessor? (5) On a scale of 1–5, how easy was it to use?

| Tester | Who (no names: e.g. "homeowner, 60s") | Tasks finished (of 5) | Ease (1–5) | Trusted it? | What confused them | Their best suggestion |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

**What I changed because of the testers:** [List 2–3 changes. For example, if testers missed the "Need a person?" panel, move it higher; if they didn't understand "assessed value," add a plain-language tooltip.]
