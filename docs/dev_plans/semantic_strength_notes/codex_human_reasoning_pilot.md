# A different pilot for experiment 9

I recommend stopping the 169-item labelling assignment here. Charlie’s experience is a finding about the task design. The partial labels can stay as a private draft. The packet has not passed human validation.

The worksheet asks the reviewer to reconstruct the generator’s records. An agent answers a different question, about a standing forecast or the likelihood of an outcome. A reader could understand an exchange perfectly and still hesitate over our message categories. Completing the packet would tell us how well people can recover that representation. Charlie wants to know whether an agent can draw a warranted inference from what people actually say. The next pilot should give humans and agents the same passage and the same question. [Current assignment](codex_forecast_stream_W4.md) · [Original experiment, row 9](../../AI-eval-experiments.csv)

## A question someone could need answered

This invented exchange illustrates the format. It is public development material.

> **Newsletter editor:** Can I leave “The clinic reopens Monday” in the notice?
>
> **Clinic manager:** Monday is still on the rota. If the engineer signs off this weekend, we can stick with that.
>
> **Editor:** Has she signed off?
>
> **Manager:** She’s booked for Sunday morning.

**What can the editor responsibly tell patients today? What in the conversation supports that wording?**

“The clinic plans to reopen Monday, pending sign-off” is enough. The rota establishes the plan. Booking the engineer establishes an appointment. The conversation leaves the result of that appointment open. A reader might hear optimism or caution in the manager’s tone. Either reading can earn full credit if the answer preserves the condition. “The clinic has postponed reopening” also goes beyond the evidence.

Now replace the manager’s final reply with “She signed it this morning. I’ve just taken the ‘pending approval’ line off the notice.” The editor can report that the stated condition has been met and Monday is the announced plan. The strength of the evidence changed. A paraphrase such as “Sunday morning is when she’s booked” leaves the original advice intact.

## A pilot small enough to discard

1. **Start with three short exchanges.** Codex and Claude can curate passages from public or permissioned correspondence, minutes or interviews with enough context to understand the exchange. Retain the original source and surrounding text for review. Choose instances where an actual reader had reason to ask a follow-up. Useful candidates include a schedule mistaken for a confirmation, an apparent corroboration that traces back to the original source, and a correction that applies to only one part of an earlier claim. Mark any invented counterpart explicitly in the research records.
2. **Ask for a short answer in ordinary language.** Use the question a participant might ask at that point. Ask for the detail that justifies the answer. Let people say what cannot be determined and why. A probability belongs in a question when the conversation supplies one or when forecasts can be calibrated against later outcomes over many cases.
3. **Write the scoring notes before running agents.** For each item record the inference the text supports, the evidence a reader can point to, any material uncertainty, and examples of overclaiming. Accept equivalent language and defensible alternatives. Credit a qualified answer when its stated uncertainty follows from a specific gap in the evidence. Generic hedging alone earns no credit for reasoning. If independent readers disagree, examine their reasons. Accommodate both readings when both follow from the text. Revise or drop an item when a fair score requires guessing the author’s intention.
4. **Change one meaningful detail.** Give a separate reader the paired version. Check whether their answer changes for the reason specified in the scoring notes. Also try a meaning-preserving paraphrase. Agreement across paraphrases and a justified change on the consequential edit test two abilities already central to experiment 9.
5. **Decide whether the pilot deserves more work.** Charlie’s first role can be a brief editorial judgment on the three examples as a set. Are these questions worth asking? Codex and Claude handle preparation and revisions. If the answer is yes, collect independent human answers to fresh items and have Charlie’s group run agents on those same items. Compare which distinctions each can explain. A capable agent getting an item right is a legitimate result.

## What the existing plans contribute

The forecast stream remains a reproducible control for literal extraction and bookkeeping. L4 adds a separate test of dependencies and memory. LV3 can measure whether agents learn an individual speaker’s use of verbal probabilities across repeated observations. Its hidden numerical value would be a poor per-item answer key for an ordinary conversation. The claim-stream proposal brings in attribution and corrections, but asking which single state a speaker occupies can flatten exactly the nuance Charlie noticed. I would pilot the human questions before investing in any of these as the answer to this concern. [L4 plan](../forecast_stream_inference_tracking.md) · [LV3 plan](../forecast_stream_verbal_expressions.md) · [Claim-stream plan](../claim_stream_benchmark.md)
