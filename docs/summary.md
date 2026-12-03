# NOLA Assessment Navigator: Project Summary

**Live prototype:** https://nola-assessment-navigatorhg.streamlit.app · **Code:** https://github.com/harrisongoldberg121-netizen/nola-assessment-navigator · *Student prototype, not an official tool.*

## What the tool does
The Navigator helps New Orleans owners understand their property tax in three layers:
- **Layer 1, general guidance:** a chatbot that answers questions about values, millage, exemptions, freezes, appeals and deadlines using 13 official sources. Every answer is cited and names a person to contact.
- **Layer 2, my property:** search an address, including a condo unit. The tool pulls the record from the **course-provided 2026 assessment roll** (163,135 tax bills) and the City's official tax bills, then shows market value, assessed value, exemptions, freeze status, the 2026 tax, the change from 2025, and where the tax goes.
- **Layer 3, market context:** how the property compares with similar properties in its census block group, recent nearby sales (a chart and a map), the Zillow trend for its ZIP code, and a parish-wide "Are assessments fair?" sales-ratio analysis.

## What works
- **Course roll integrated:** values match the official 2026 bills exactly (e.g., 726 St Peter St: $164,840 assessed, $22,002.86 tax). Owner names and mailing addresses are removed.
- **Homes, freezes and condos:** tested on homes with homestead plus a freeze, homestead only, no homestead, a veteran exemption ($12,000 total), and condo units (1201 Canal St has 236 units in a picker). Exempt properties such as City Hall show their values instead of an error.
- **Adaptive help:** "Your situation" asks follow-up questions only when they apply (e.g. income only after "65 or older"), then lists the exemptions the owner may qualify for and the estimated savings. Suggested questions change with the property (no homestead, freeze, a big increase, sale price below value, condo), and every answer offers 3 tailored follow-ups.
- **Reliable citations:** the app checks every citation, removes invalid ones, and builds the Sources list itself.
- **Professional design:** navy and gold civic theme, summary cards, 7 charts and a map.
- **Corrected millage:** 2026 bills charge 133.48 mills on the East Bank, not the Treasury table's 131.99 (levee 12.28 vs 10.79). The $300K worked example is now $3,090.

## What doesn't work yet
- **Freeze types:** the roll's freeze codes (1–4) aren't documented, so the app says "freeze on file" without the type.
- **Square footage:** living area, bedrooms and condition are placeholders in the course roll, so comparisons use value, location and property type, not size.
- **Recorded sales:** the roll has no verified-sale flag, so some "sales" may be family or non-market transfers. Very high or low price ratios are filtered out.
- **Special districts:** estimates use East Bank rates. The official bill (shown when available) includes special districts like the Downtown Development District.
- **Free tier limits:** chatbot answers take about 10–25 seconds.

## Plan for the final
1. Confirm freeze-code meanings with the Assessor and show the freeze type, plus a warning when a frozen value is above current market value.
2. Add a printable "appeal evidence sheet" listing nearby sales, the owner's ratio, and the deadline.
3. Add West Bank and special-district rates to the tax estimate.
4. Run the 10-question test set again on the new version and track accuracy over time.
