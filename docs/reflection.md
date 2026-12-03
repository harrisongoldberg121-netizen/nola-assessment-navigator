# Reflection: Building the NOLA Assessment Navigator

*Harrison Goldberg · Final Project · December 2026*

> **Draft:** written from the project record. Read it, rewrite it in your own words, and fill in the bracketed parts before you submit. This paper is graded on *your* reflection.

## What I built
The NOLA Assessment Navigator is a web tool that helps New Orleans homeowners understand their property taxes. An owner can ask general questions about assessments, exemptions and appeals; look up their own property; and see how it compares to nearby properties and recent sales. It runs on Streamlit with Google's Gemini model and draws on three kinds of data. The first is a knowledge file of 14 official sources (CLAUDE.md). The second is the course-provided 2026 Orleans Parish assessment roll. The third is the City of New Orleans' official tax bills. In its final form it answered all 25 questions in my test set correctly, after I fixed seven that it first got wrong or only partly right.

I built almost all of it by working with an AI coding agent. This paper is about what that partnership was good at, where it failed, and what I learned about building a public-facing tool for people who need the information to be right.

## Where AI helped
**Speed on unfamiliar ground.** At the start I didn't know how Orleans Parish assessment worked: what a mill was, why the rolls open in summer, or who the Board of Review is. The agent researched official sources and turned them into a structured knowledge file in one session. Later it built things I couldn't have built alone in the time I had: a Python app, an address-matching pipeline against the City's map services, a PDF reader for tax bills, and seven charts. [Add your own example of something you didn't know how to do and watched it do.]

**Working around obstacles.** The project kept hitting walls, and the agent usually found a way through:
- My laptop had no working Python at first, so it did the Zillow analysis with SQLite and command-line tools.
- The Census API needed a key, and FEMA's API was down, so it switched to the City's open permits data.
- I never received the assessment roll at first, so it found the City's tax bill service and read the official bill PDFs to make property lookup work.

**Catching things I wouldn't have checked.** The most valuable moment was when it cross-checked a real tax bill against the City's published millage table. The table adds up to 131.99 mills, but the 2026 bills actually charge 133.48, because the levee millage on the bills is 12.28 instead of 10.79. Every worked example I'd written was slightly off. It proved the correct rate by reproducing one property's bill to the penny ($164,840 × 133.48 mills = $22,002.86). I wouldn't have thought to test the official table against an actual bill.

**Turning feedback into a checklist.** My Part 3 grade (21/30) listed specific gaps: no testing on homes with homestead or freezes, no condo handling, unreliable citations, no comparisons with nearby properties, and no use of the course roll. The agent treated each point as a requirement. It loaded the roll (163,135 properties, with owner names removed), added a condo unit picker, tested five kinds of homes, built a neighborhood comparison and sales-ratio charts, and wrote code that checks every citation before it's shown.

## Where AI failed
**Confident, outdated facts.** My first CLAUDE.md said the 2026 appeal deadline was August 18. My professor's feedback flagged the appeal calendar, and it turned out the agent had used numbers from the previous year's cycle. The real dates were July 15 to August 17 for open rolls, with appeals due August 20, because August 15, 2026 fell on a Saturday. It had also flagged a conflict over the Louisiana Tax Commission deadline (10 business days vs. 30 calendar days) but hadn't settled it. Both were only fixed when I asked it to check official pages instead of news articles and commercial sites. **The lesson: AI research is a first draft. Anything an owner could act on, like a deadline or a dollar amount, has to be traced to an official page.**

**Citations that look right but aren't.** In testing, the chatbot often put a real source number on a sentence that source didn't support, or cited section numbers like "[2.8]." Code now removes invalid citations, but the model can still cite the *wrong* valid source (for example, citing a state statute for the millage rate). Citations make answers look trustworthy, which makes a wrong citation worse than none.

**Guessing when the sources were silent.** Most partial answers in testing came from questions my knowledge file didn't cover:
- It implied a homestead start-date rule for new owners that no source states.
- It invented valuation factors for condos.
- It suggested that a unit without homestead must be a rental.

These were fixed by writing down what we *don't* know, so the bot could say "I'm not sure" and hand off.

**Fixes that broke other things.** When I added a rule telling the bot to lead with its conclusion on deadline questions, the failed question (Q10) passed. But a different question (Q5, about a new owner's homestead) got *worse*: the bot started opening with an unrelated "the appeal deadline has passed." Prompt changes interact. After that I re-ran nearby questions, not just the one I was fixing.

**Things it couldn't, and shouldn't, do for me.** The agent couldn't sign in to GitHub or Streamlit, create my API key, or verify my age with Google. It also refused to test the lookup on private homes without permission, which was annoying at the time but correct. I had to own those steps. I also shared my API key in the chat by mistake, which taught me to treat keys like passwords. And it couldn't run user testing; only real people could do that. [Describe how your user testing went and one thing that surprised you.]

**Technical surprises.** The first model I picked timed out on the free tier, and the chat area once displayed dollar amounts as scrambled math formulas because Streamlit reads "$" as LaTeX. Neither was hard to fix, but each needed a person to notice it on the live site.

## What I learned from this course
[Write this section yourself. Some prompts to start from:
- What did you think AI could do at the start of the semester, and what do you think now?
- What does "human in the loop" mean to you after building this?
- Which course reading or discussion changed how you approached the project?
- What would you tell a city agency thinking about putting an AI assistant in front of residents?]

From the project itself, a few lessons stand out:
1. **The instruction file is the product.** CLAUDE.md started as an assignment and became the bot's actual knowledge and rules. When the bot misbehaved, the fix was almost always to write something more clearly in that file, not to change code.
2. **Test with real questions, and keep the test.** A fixed set of 25 owner questions turned vague impressions ("it seems good") into numbers (19 of 25 correct, then 25 of 25) and showed exactly what to fix.
3. **Say what you don't know.** The most trustworthy answers were the ones that said "I'm not sure" and named the office that knows.
4. **Structure beats instructions.** Giving the bot the actual special-district lines from a tax bill worked better than telling it to be careful.
5. **Public tools need a human backup.** Homeowners facing a tax sale need a phone number and a person, not a paragraph. I designed the handoff before I designed the charts.

## Changes since my final draft (Part 3)
- **Integrated the course assessment roll.** It now powers every property lookup: market and assessed values, homestead, freezes, veteran and first-responder exemptions, last sale, and location. Owner names, mailing addresses and taxpayer IDs are removed.
- **Condo support:** typing a unit ("1201 Canal St #201") goes straight to it; typing the building lists all of its units.
- **Tested homes with homestead, freezes and veteran exemptions,** plus exempt properties like City Hall, which now show their values instead of "no bill found."
- **Layer 3, market context:** a neighborhood comparison by census block group, nearby recorded sales with a sales-ratio chart and map, a ZIP-code trend from the Zillow data, and an "Are assessments fair?" page from the course's sales-ratio analysis.
- **Corrected the 2026 millage** to 133.48 (bill-verified), which changed the worked example from $3,056 to $3,090.
- **Reliable citations:** the app removes invalid citations and builds the source list itself.
- **Adaptive help:** a "Your situation" questionnaire that only asks relevant follow-ups, property-specific suggested questions, and three tailored follow-ups after each answer.
- **Professional redesign:** civic color scheme, tabs, summary cards, and infographics.
- **25-question test set, with seven fixes:** deadline reasoning, new-owner homestead, ownership-length myth, special districts, condos, owner privacy, and tax-sale referrals.
- **Human backup plan:** a "Need a person?" panel with who to call and when, plus a referral to free legal aid for tax sales.

## What I would do next
I'd confirm with the Assessor what the roll's freeze codes mean, so the tool can warn owners who may be in the freeze "tax trap." I'd add a check that each citation actually supports its sentence. I'd launch the student navigator program in my backup plan with a real partner. Most of all, I'd keep testing with real homeowners, because they ask questions I didn't think of. [Add one thing your testers asked that you didn't expect.]
