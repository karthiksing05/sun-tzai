# Listening for the source · Colab validation

## Before training

I sampled both output modes after the base pass and checked all exact matches. All 20 unaided matches among 687 questions were I.18. None matched the assigned section. The most convincing imitations sounded old-fashioned without using this edition's words.

- For hesitation, “When the time is ripe, strike with all your might” sounds like a motivational paraphrase. It lacks the drawn crossbow image of V.15. The selected VII.21 suggests stopping to think, almost the reverse of what the reader needs.
- The reply “When the situation changes, it is better to change your path” echoes the wording of the question. I would attribute it to an assistant mimicking an aphorism.
- On getting past frustration after a conflict, the selected XII.20 works because anger can pass. The free answer about an unfinished war adds a fresh military image without connecting to the feeling.
- For distinguishing a necessary struggle from wasted effort, XII.17 offers a clear criterion. The free answer about knowing when a fight is worthwhile circles back to the question.

Nearest search found 139 assigned passages. The base student selected 81. At this stage I would trust search more than the model's preference among the eight results. The grading scheme recognizes only the reference section for each synthetic prompt, so it can miss good alternatives.

## First SFT checkpoint · separate Apple Silicon smoke test

I wrote twelve new questions after training began, checked that none matched training text, and tried the first saved adapter on the MLX 4-bit base. This is a portability test. MLX and Colab use different quantized base weights and runtimes. I read the plain, instructed and selected outputs.

The selected verses for reconsidering a study habit (VI.28), acting after preparation (V.15), moving on from a disagreement (VII.36) and cooperation despite dislike (XI.30) work well. X.24 about disgrace and duty helps someone afraid to walk away. The identical passage feels strained when the problem is overcommitment. The reply to a friend cancelling was generic. I would count questions 2, 4, 6, 7, 8, 9 and 11 as clear fits, though the language of X.25 is severe.

Neither unaided condition produced a single complete matching excerpt. The recurrent “Hence his victories…” openings sound like an imitation of the translation. Several endings are incoherent. I would not recommend free generation from this combination of base and adapter. The training-platform validation below is the appropriate comparison across checkpoints.

## Supervised checkpoints

Scores on 687 validation questions are shown below. I used the full trimmed output for exactness and the supplied reference section for relevance. The direct prompt requests one passage.

| Checkpoint | Direct exact | Direct reference | Selected reference | Flagged frames |
|---|---:|---:|---:|---:|
| Base | 20 | 0 | 81 | 2 |
| Epoch one | 568 | 10 | 163 | 0 |
| Epoch two | 583 | 15 | 177 | 0 |

These results are consistent with memorizing passages far more readily than learning which one a reader needs. In epoch one VIII.4 appeared 124 times unaided. By epoch two X.24 alone appeared 178 times. X.24 is a good answer to a conflict between duty and reputation. Repeated across a quarter of the questions it loses its value as advice.

On the twelve-question panel, I saw the same seven clear fits in the first Colab selection run as in the MLX selection run. The second Colab checkpoint improved the insult response by choosing XII.18 about resisting pique. The advice for a friend who repeatedly cancels deteriorated. IX.19 imputes an adversary's motives without evidence, which could make the situation worse. IV.4 on knowing but failing to act also lost the point about the fear of public failure. In that case I preferred the first epoch. The benchmark nevertheless selects epoch two on aggregate.

The local second-epoch MLX run still produced no exact text in either unaided condition on this small panel. In Colab the directly instructed adapter usually reproduces an excerpt. The plain answers can also splice clauses together. I trust the constrained interface for authentic wording. Its practical value still rests on the quality of the chosen analogy.
