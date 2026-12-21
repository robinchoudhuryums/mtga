<!-- status: OPEN deck=S since=2026-12-21 -->
# Yuma pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** A pile-first board for a NEW Historic Brawl deck: commander **Yuma,
Proud Protector** (Naya, R/G/W), inspired by deck 28 (Standard Naya Dinosaurs). Delete once
the deck is drafted and these findings are folded into its `#: notes:`. A scratchpad, not a
source of truth.

**Source list:** the owner's 2026-12-21 paste — 187 distinct cards (56 lands, 16 Deserts,
56 Dinosaurs; 102 owned; 48 also in deck 28). Builder project `yuma` (seed key `S`).
For a NEW deck nothing is deduplicated against other decks: copies are fungible, so a card
deck 28 already runs is as available here as anywhere.

## 1. The decision framework

Yuma: *costs {1} less per land card in your graveyard* ({5}{R}{G}{W}, MV 8) · *whenever she
enters or attacks, you may sacrifice a land; if you do, draw a card* · *whenever a Desert card
is put into your graveyard from anywhere, create a 4/2 green Plant Warrior with reach.*
**Yuma is a LANDS commander, not a Dinosaur one** — nothing in her text cares about creature
types. The pile carries two engines, and the framework grades both.

- **F1 — Yuma's price is 8 minus the land cards in your graveyard.** Every card that puts a
  land into the graveyard (fetch lands, a sacrificed Desert, a cycled Desert, a milled land,
  a discarded land) is a commander DISCOUNT. Count them; with ~6 by turn five she costs 2–4.
  A fetch land is not a mediocre dual here — it is a discount plus two landfall triggers.
- **F2 — A Desert reaching the graveyard is a 4/2 reach body.** "From anywhere": cycled from
  hand, sacrificed, milled, or fetched-and-sacrificed all count. So a Desert is graded on how
  easily IT goes to the graveyard (cycling, a self-sacrifice ability), not on its mana alone.
- **F3 — Land recursion multiplies F1, F2 and landfall.** A land returned from the graveyard
  re-triggers landfall and can be sacrificed again (another Plant, another Yuma draw). A
  recursion engine is worth what it loops, so it scores with the deck's land-to-graveyard count.
- **F4 — Dinosaurs are the FINISHER layer, and the commander pays none of them.** Grade a
  Dinosaur on raw impact per mana in a ramp deck, plus anything it gets from the LAND engine
  (enrage from Plant blocks, landfall, Ghalta's power discount). A Dinosaur-only payoff
  (Gishath, Pantlaza, Regisaur Alpha) earns a slot only if the final list fields enough
  Dinosaurs for it — state the count when grading one (G-59).
- **F5 — 100-card Brawl floor (per-60 scaling).** A needs interaction 12 and a sum of 19
  (B: 7 / 12). Naya interaction is mostly damage, fight, exile-a-creature and artifact /
  enchantment answers; count each kind.
- **F6 — The G-42 shape:** a card that empties our graveyard of lands (graveyard hate that
  hits us), or destroys our own lands without returning them, fights F1–F3. Read for it.
- **F7 — Ownership is information only.** Optimal list first; craft cost reported at the end.

**Variant signal to watch (Stage 2, rule 7):** if the Dinosaur cluster keeps grading as
"strong card, no help from Yuma", that is a Dinosaur commander (Gishath / Pantlaza / Etali /
Ghalta) asking to be its own deck — decide at the end, not mid-batch.

## 2. Standing error list
(none yet)

## 3. Cross-batch observations
(none yet)

## 4. Running verdicts
Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

## 5. Consolidated plan (live)
(after batch 1)
