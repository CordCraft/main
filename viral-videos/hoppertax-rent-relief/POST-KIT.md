# HopperTax: "Your rent just got you a tax discount"

A 30-second vertical video (1080x1920, 30 fps, -14 LUFS) for TikTok, Reels, Shorts and WhatsApp Status.

## Angle

**Hook:** "Paying rent in Nigeria? The new tax law just gave you a discount."

**Why it should travel:** almost every working adult in Lagos and Abuja pays rent, few know that rent relief exists under the Nigeria Tax Act 2025, and the first annual returns under the new law are due on 31 March 2027. It is useful, specific and timely, and it ends by asking the viewer to send it to someone who pays rent.

**Who shares it:** renters forwarding it to friends, flatmates and family WhatsApp groups. HopperTax agents can also post it to their own audiences as value-first content.

## Beat sheet

| Time | On screen |
|---|---|
| 0.0 to 2.8 s | Paying rent in Nigeria? / The new tax law just gave you **a discount.** |
| 2.8 to 7.0 s | RENT RELIEF · NIGERIA TAX ACT 2025 / **20%** of your yearly rent comes off your taxable income / Capped at ₦500,000 |
| 7.0 to 13.4 s | Say you earn ₦5,000,000 / and pay rent of ₦1,500,000 / your rent relief **₦300,000** |
| 13.4 to 19.6 s | Tax without it ~~₦690,000~~ / Tax with it **₦636,000** / **You keep ₦54,000** (illustrative note) |
| 19.6 to 24.2 s | **The catch?** Nobody claims it for you. / Your 2026 return is due **31 March 2027** |
| 24.2 to 29.8 s | HopperTax / Interviews you like a great accountant would / Preparation: free / Filing: ₦5,000 / hoppertax.com / Send this to someone who pays rent. |

## Caption

> Paying rent in Nigeria? The Nigeria Tax Act 2025 lets you take 20% of your rent (up to ₦500,000) off your taxable income. Most people never claim it.
>
> HopperTax prepares your return free and files it for ₦5,000. Link in bio.

**Hashtags:** #NigeriaTax #TaxTok #LagosLiving #RentInLagos #PersonalFinanceNigeria #NigeriaTaxAct #MoneyTips #HopperTax

**Pinned comment:** "Employed and on PAYE? You can still claim rent relief. Ask us how in the replies."

**YouTube Shorts title:** Rent relief Nigeria 2026: how renters pay less tax

## Posting plan

- **When:** weekday evenings, 7 pm to 9 pm WAT, or lunchtime, 12 pm to 2 pm WAT. In the first week, post at both times on different days and keep whichever wins.
- **Where:** TikTok, Instagram Reels, YouTube Shorts, the HopperTax WhatsApp channel and the founder's own X and LinkedIn. Upload natively everywhere; do not cross-post links.
- **Cover:** `hoppertax-rent-relief.cover.jpg`.
- **Boost:** if the 3-second hold rate beats 60% organically, put a small Reels or TikTok Spark budget behind it, targeting renters aged 24 to 45 in Lagos, Abuja and Port Harcourt.

## A/B hook variants

Re-render with only the `hook` scene changed:

1. "₦54,000. That is what renters in Nigeria forget to claim."
2. "Your landlord just saved you tax. You probably did not notice."
3. "Rent in Lagos? Read this before 31 March."

## Sources for every figure

| Figure | Source |
|---|---|
| Rent relief of 20% of annual rent, capped at ₦500,000 | `src/lib/tax/nigeria.ts` in CordCraft/hoppertax (`RENT_RELIEF_RATE`, `RENT_RELIEF_CAP`), implementing the Nigeria Tax Act 2025 |
| 2026 PIT bands (0% to ₦800k, 15% to ₦3m, 18% to ₦12m, and so on) | `PIT_BANDS_2026` in the same file (Nigeria Tax Act 2025, Fourth Schedule) |
| ₦690,000, ₦636,000, ₦54,000 | Computed from those bands for ₦5,000,000 income and ₦1,500,000 rent, before pension, NHF and other reliefs |
| Annual return due 31 March of the following year | HopperTax `/tax-guide` page copy |
| Preparation free, filing ₦5,000 for individuals | `src/lib/pricing.ts` and `docs/PRICING-CHANGE-2026-08.md` |

**Owner check before posting:** please confirm you are comfortable with the illustrative example, and with the pinned comment's PAYE line. Employees often claim rent relief through their employer, so the comment invites questions rather than making a promise.

## Measure after 48 hours

3-second hold rate, average watch percentage, shares, saves, and clicks through to hoppertax.com (add `?utm_source=tiktok&utm_campaign=rent-relief` style tags to each bio link).
