# Sources and rights · BB-20261129-017 · Why aren't credit card numbers random?

All sources below were opened in this run (2026-11-29) through fetch agents (no browser). Passages ≤15 words.

## Claim ledger
| # | Claim (where used) | Source 1 | Source 2 / cross-check |
|---|---|---|---|
| 1 | The first digits of a card number identify the issuer (issuer identification number, first 6-8 digits) (S2 narration "The first digits name the issuer", label "issuer · first 6-8", caption TL;DR, description) | ANSI, "Issuer Identification Numbers" (ansi.org/about/roles/registration-program/iin, undated): "uniquely identify a card issuing institution"; "All interchange IINs are eight digit numbers"; revised ISO/IEC 7812-1 "formally published in January 2017" | Chase, "What is a Credit Card Number & What Does it Mean?" (chase.com, undated): "This set of numbers collectively identifies the financial institution" (first 6 digits, IIN/BIN). Visa, "8-digit BIN expansion" (issuer/processor PDF): "Starting April 2022, Visa will only assign 8 digit issuing BINs." |
| 2 | Visa cards start with a 4 (S2 narration + label "4 = Visa") | Scientific American, "What Is the Luhn Algorithm?" (editor's note 11/11/25): "Visa cards always begin with a 4" | Chase (as above): "Visa cards begin with the number 4." |
| 3 | The middle digits identify your account (S3) | Chase: "The next 9 to 12 numbers identify the unique card member and account." | ANSI national IIN structure: "Issuer Identification Number · Individual Account Identification · Check Digit" |
| 4 | The last digit is a check digit computed from the others (S3 "It checks all the others", label "check digit") | Scientific American: "The final digit, sometimes called the check digit" | Wikipedia, "Luhn algorithm" (en.wikipedia.org/wiki/Luhn_algorithm): check digit = number that makes the sum a multiple of 10; Chase: "The last digit serves as a final check for payment processors." |
| 5 | The steps: double every second digit counting from the right; a two-digit result has its digits added; total must end in zero (multiple of 10) to pass (S4-S6) | Scientific American: "Starting from the right, double every other number." / "Sum all the resulting digits (not numbers)." / "If the result is not a multiple of 10, then the credit card number is invalid." (example: 7 doubled gives "1 + 4 = 5") | Wikipedia: from the right, double every second digit; if greater than 9 subtract 9 (same as adding the digits); sum must be a multiple of 10 |
| 6 | Worked example: made-up 5281373 → contributions 5,4,8,2,3,5,3 = 30 (passes); 5291373 → 31 (fails) (S4-S7, hook field "5291 373") | Own arithmetic, checked in code (scenes.py asserts sum == 30 and 31) | Steps per #5. The number is 7 digits, not a card number. |
| 7 | Changing any single digit stops the total ending in zero: a single-digit typo is caught (S7, pearl) | Scientific American: "If you mess up any single digit ... the Luhn algorithm will detect it." | Wikipedia: "will detect all single-digit errors" |
| 8 | IBM scientist Hans Peter Luhn patented it in 1960 (S8, label "H. P. Luhn · IBM", stamp "1960") | Scientific American: "named after IBM researcher Hans Peter Luhn, who patented it in 1960." | Wikipedia: "IBM scientist Hans Peter Luhn"; US patent 2950048A "Computer for Verifying Numbers", issued 23 August 1960 (Google Patents page could not be fetched; patent number not shown on screen) |
| 9 | It stops typos, not thieves (S9, one-liner) | Wikipedia: "designed to protect against accidental errors, not malicious attacks" | Stripe, "What is the Luhn algorithm and how does it work?" (updated 21 April 2025): "it does not provide security against malicious attacks"; Scientific American: passing "does not guarantee a credit card number is valid" |
| 10 | A checkout page can flag a wrong digit before asking any bank; the instant red warning is often Luhn's math (S1, S9) | Stripe: "the payment system uses the Luhn algorithm to verify that you entered a valid credit card number before processing the transaction." | Scientific American: "the computer handling the transaction can also run the check without needing to contact any third party." "Often" because forms can reject numbers for other reasons. |
| 11 | Knowledge pearl: catches almost every swap of neighbouring digits, except 09 ↔ 90 | Scientific American: "with the one exception of flipping 09 to 90 or vice versa" | Wikipedia: "will not, however, detect transposition of the two-digit sequence 09 to 90" |

Leads not used: Wikipedia's "devised back in 1954" (not supported by its own citation; cut); ISO 2016 news page (could not be fetched); Wikipedia "Payment card number" (could not be fetched); network ranges for Mastercard/Amex/Discover (not needed; Mastercard also issues 2-series numbers).

## Fact-check
- Pass 1 (self, before scripting): core claims #1-#5, #7-#9 PASS on the sources above.
- Pass 2: see post.json qa.fact_check.

## Asset provenance
- All visuals drawn in code (Pillow) for this episode (scenes.py): generic unbranded card, digit tiles, simplified patent-style drawing (invented, not the patent's figures), checkout field. No logos, brand marks or real card numbers; the card shows masked digits or random flicker; the worked example is a made-up 7-digit number.
- Fonts: Inter (SIL OFL); DejaVu Sans Mono not used on screen.
- Narration: Kokoro af_river, Apache-2.0 (synthetic AI voice).
- Sound effects and music bed: synthesized (templates/sfx.py), no samples.
- Brand mark: Bonus Braincell (own).
