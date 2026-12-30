# Teacher review · before scoring

These judgments refer to generated questions and their assigned passages. The answer words come from the Giles text. The student has not produced these examples.

| Section | Question or scenario | My assessment |
|---|---|---|
| 5.21 | “When picking a dance troupe for the recital, should I look for solo stars or people who blend well as a unit?” | Strong. A reader can connect combined energy to the choice between individual talent and ensemble cohesion. I would keep it. |
| 5.21 | “I'm putting together a potluck for the reunion. Should I ask everyone to bring one huge dish or several small things?” | Weak. Both arrangements are collective. The verse about reducing reliance on individuals does little to resolve the quantity question. I would drop it. |
| 2.19 | “Is it better to just finish the group project so we can move on, or should we keep tweaking it forever?” | Good match for an endless campaign, though “forever” makes the preferred answer too obvious. I would keep some subtler examples alongside it. |
| 7.2 | “Trying to organize a group trip with everyone's different schedules and tastes. How do I get us all on the same page before we book the hotel?” | Good. The sequence of assembling, harmonising, then settling into camp maps neatly to the dilemma. |
| 8.5 | Knowing the bake sale venue yet feeling lost while placing tables | Partial. Knowing a layout without being able to use it illustrates the line, but the question never suggests that plans need to change. |
| 2.16 | CPU pilot about promising children treats for gardening | Reject. The passage explicitly connects rewards to killing. A semantic association with incentives does not make the whole quote suitable. This section is restricted to study. |

The everyday settings sound modern. Repeated “Should I … or …?” formulations and leading choices suggest synthetic prompts. The quotes read like a historical military translation, often more severe than an adviser would sound. I would attribute their English wording to Giles. Nothing about a quotation copied from the source establishes that a student learned the style. That requires looking separately at unsupplied text and the appropriateness of the chosen passage.

## Broader questions · before advice scoring

I sampled the first 445 general generation calls before seeing their grades. These examples illustrate why the question needs a recognizable decision even when it is short.

| Section | Question | My assessment |
|---|---|---|
| 11.30 | How should I act when I must work with someone I dislike? | Keep. The people from Wu and Yüeh in a boat during a storm offer a memorable reason to cooperate without asking the reader to pretend to like anyone. |
| 5.15 | How do I move from thinking to actually doing? | Keep. The drawn crossbow makes preparation and commitment feel different. The verse sounds like the translation and needs little explanation. |
| 5.9 | How do I handle many different emotions at once? | Drop. Mixing flavours is an attractive analogy for complexity, but gives no direction on what to do with the emotions. |
| 13.4 | How can I know what will happen before I make a big choice? | Drop. Saying that foresight is useful leaves the actual question unanswered. |
| 7.16 | Should I pursue one path or explore many? | Weak. “Must be decided by circumstances” recognizes the choice but offers no criterion to decide. |
| 4.13 | Should I focus on being perfect to succeed? | Drop. “Making no mistakes” could encourage perfectionism. A poor match for an everyday personal dilemma. |

The paired alternatives and very general wording make some questions feel machine-generated. The specific project and friendship scenarios often carry more information about what would actually help. The training pool should allow both lengths and exclude plain fact retrieval.

## Comparison after grading

The 31B judge scored the dance troupe 4 and the potluck 1. It gave the project completion question 4, the group trip 3 and the bake sale layout 3. It gave the cooperation and crossbow questions 4 each. The perfectionism example received 2. These align with the main distinctions I saw in the sample.

Three answers I found unhelpful still received 3. They were the emotions and flavours pairing, the circular appeal to foresight and the question about one or many paths. I removed those along with other weak examples in the [editorial exclusions](../data/editorial.jsonl). The initial scores remain available for audit. I did not review all 7,418 pairs. A grade of 3 is a noisy signal.
