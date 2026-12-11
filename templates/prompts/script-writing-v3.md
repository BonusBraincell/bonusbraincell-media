# Script writing v3 · write for the ear (2026-12-11)

Use this for every episode script, Autopilot and Pick Mode. It replaces the "tts = caption" habit: one
script now produces **four synchronized outputs per scene**. Facts and the claim ledger rules are
unchanged (every claim sourced in `sources-and-rights.md`, no fabrication, attributed forecasts).

## The narrator
An intelligent, curious person explaining something fascinating to a friend. Documentary curiosity,
great-teacher clarity. Never someone reading bullet points, never a hype voice.

## The four outputs (spec fields per scene)
| Field | What it is | Rules |
|---|---|---|
| `narration` | What the narrator says, in normal written English (numbers as digits are fine; the normalizer handles them) | Spoken English: contractions, connected thoughts, varied sentence length, one idea flowing into the next |
| `caption` | Subtitles of the narration, split with `\|` at natural phrases | Exactly the narration's words, in order. Used for on-screen subtitles and for animation cue phrases |
| `on_screen` | The short graphic text: titles, labels, the big number | Short, mobile-readable ("USA: #1 oil producer"). Never read aloud verbatim, never pasted into narration |
| `delivery` | `{beat, emphasis[], pace, note}` | Beat = opening / context / explanation / reveal / conclusion. Emphasis = 1-2 words that carry the meaning. Note = how it should feel |
| `animation` | What moves, and on which phrase | Motion must show what the words can't (cause → effect, scale, cross-section). Name the phrase it lands on |

Also set `"narration_engine": "v3"` in the spec, and `beat` on each scene (copy of `delivery.beat`).

## Emotional arc (sets the narrator's pace; never exaggerated excitement throughout)
- **Opening:** curious and engaging. Start inside the idea: an event, a contradiction, a familiar moment, a demonstration.
- **Context:** conversational and confident.
- **Explanation:** clear and deliberate; the narrator slows down here automatically (speed 0.95).
- **Reveal:** subtle surprise, lower and closer, not theatrical.
- **Conclusion:** satisfying; land one line people can repeat.

## Write like this
> In April 2020, something happened in the oil market that sounds almost impossible. Instead of paying
> someone to buy oil, traders were actually paying people to take it off their hands. And the reason had
> surprisingly little to do with the oil itself.

## Not like this
> Oil prices fluctuate. Supply changes. Demand changes. But something strange happens. Prices go negative. How is this possible?

## Rules
- Contractions (it's, don't, that's) unless you're stressing the word.
- Vary sentence length: a long connected sentence, then a short one. No runs of 3-5 word fragments.
- Connect ideas with spoken transitions ("so", "which means", "and that's why", "on the way down, it flips").
- One rhetorical question at most, two if the structure truly needs it.
- No ellipses or em dashes (dead air in TTS; house style). No "!" for energy.
- No formula hooks: "Did you know", "Have you ever wondered", "Here's the crazy part", "But here's where things get interesting", "What if I told you", "Imagine this", "Buckle up". Vary the opening structure by topic: surprising event, apparent contradiction, familiar experience, thought experiment, unexpected statistic, visual demonstration, counterintuitive question, overlooked explanation.
- No AI vocabulary (delve, tapestry, seamless, game-changer, testament to, moreover, fascinating, incredibly).
- No fake humanity: no invented "um"s, stutters or deliberate grammar mistakes. Naturalness comes from phrasing.
- Length: write to the duration range at ~155 words per minute. If it's long, **cut words**. Never speed up the voice.
- Numbers: write them as people say them where it matters ("about 2.4 cents", "since 1997"); the normalizer turns "$1.5T" into "one point five trillion dollars" and "GDP" into "G D P". New acronym or name? Add it to `templates/narration/pronunciations.json`.

## Edit pass (do it before synthesis; read the script as if recording it yourself)
1. Would a knowledgeable person naturally say this out loud?
2. Does each sentence connect to the one before it?
3. Anything awkward to pronounce? (tongue twisters, stacked numbers, three acronyms in a row)
4. Is the rhythm repetitive? Same sentence starts? Same length?
5. Any word you can cut?
6. Does it create real curiosity, not manufactured hype?
7. Intelligent without sounding pretentious?
8. One memorable insight, stated once, clearly?
9. Does it sound like a person explaining, or an AI summarizing an article?
10. Still 100% accurate? Never trade nuance for engagement.

Then run `python3 templates/narration/script_lint.py spec.json` (must pass) and, after synthesis, read
`narration.json` (`unspeakable_leftovers` must be empty; `wpm_speech` 145-170).
