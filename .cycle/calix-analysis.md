# Calix pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the deck is drafted and the findings are folded into its `#: notes:`. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 82-card pile (2026-12-11), commander Calix, Guided by Fate (G/W, Historic Brawl). 29 of the 82 already sit in other decks — irrelevant here, since copies are shared across decks. Board: `builds/calix` (seed S → deck 117 once drafted).

## 1. The decision framework

Commander text: *Constellation — whenever Calix or another enchantment you control enters, put a +1/+1 counter on target creature. Whenever Calix or an enchanted creature you control deals combat damage to a player, you may create a token that's a copy of a nonlegendary enchantment you control (once each turn).*

1. **The copy trigger is the engine, and it re-runs ENTERS triggers.** The copy is a token that enters the battlefield, so an enchantment whose value is on entry (an exile-until-leaves Aura or enchantment, a fight, a token, a pump) repeats once a turn. A token copy of an Aura is not cast, so it attaches to any legal object you choose without targeting. Sheltered by Ghosts, Seal from Existence, Buried in the Garden, Secure Detention and Pitiless Fists become a removal spell EVERY turn Calix connects. This is the number that decides a card: what does a second copy do?
2. **Only NONLEGENDARY enchantments can be copied.** Oath of Ajani, Flowering of the White Tree, Karametra and the legendary enchantment creatures add a constellation trigger but never copy. Yenna is the exception: her copies drop legendary status.
3. **Every enchantment entering is a +1/+1 counter** (constellation), copies included. Counter payoffs scale with enchantment count: Conclave Mentor and Caradora (+1 each time), Mikey & Leo (a card), Phlox (cards on damage), Botanical Brawler, Seismic Tutelage (doubles), Sovereign Okinec Ahau.
4. **Something enchanted has to CONNECT.** Evasion (Angelic Destiny's flying, Storm, trample from Unflinching Courage / Crystalline Armor / Super Strength), protection (Shalai, Sigarda, Privileged Position hexproof; Sheltered by Ghosts and Thran Power Suit ward; Jennifer Walters stops instant-speed answers on your turn) and double strike (Trostani) are what turn the engine on.
5. **An Aura is a two-for-one risk.** Prefer Auras that pay on entry (they keep their value if the creature dies), Auras that come back (Angelic Destiny returns to hand; Danitha, New Benalia's Light recasts from the graveyard; Yuna returns an enchantment each end step and re-runs its entry), and creatures that protect the target.
6. **Cost reducers are counted by AURA and ENCHANTMENT spells**: Jukai Naturalist, Transcendent Envoy, Danitha Capashen, Golden-Tail Trainer (by its power). Enchantress draw: Sythis, Satyr Enchanter.
7. **G/W removal here is mostly enchantments** — which is the best news in the pile, because rule 1 makes each of them repeatable.
8. **Format:** 100-card singleton; the scaled A floor is interaction 12 and a sum of 19.

## 2. Standing error list
- (none yet)

## 3. Cross-batch observations
- Three strands share the commander: exile-on-entry enchantments (removal that repeats), voltron Auras with protection, and +1/+1 counter payoffs fed by constellation. They overlap well; the deck is all three.
- Distinctness check needed against deck 29 (Naya Enchantress, Yuna) at draft time.

## 4. Running verdicts

### Pile verdicts (all 82, one pass)

| Grade | Cards |
|---|---|
| ★★★ | Calix, Destiny's Hand; Shalai, Voice of Plenty; Sythis, Harvest's Hand; Buried in the Garden; Sigarda, Font of Blessings; Yenna, Redtooth Regent; Sheltered by Ghosts; Angelic Destiny; Seal from Existence |
| ★★ | Jennifer Walters; Botanical Brawler; Conclave Mentor; Jukai Naturalist; Mikey & Leo, Chaos & Order; Danitha, New Benalia's Light; Golden-Tail Trainer; Satyr Enchanter; Strength of the Harvest // Haven of the Harvest; Trostani, Three Whispers; Unflinching Courage; Phlox, Unorthodox Doctor; Storm, Windrider; Sovereign Okinec Ahau; Privileged Position; Yuna, Hope of Spira; Ethereal Armor; Transcendent Envoy; Danitha Capashen, Paragon; Secure Detention; With Great Power . . .; Pitiless Fists; Seismic Tutelage; Siona, Captain of the Pyleas; Psemilla, Meletian Poet |
| ★ | Overgrown Farmland; Arwen, Mortal Queen; Aragorn, Company Leader; She-Hulk, Attorney-at-Law; Caradora, Heart of Alacria; Syr Armont, the Redeemer; The Inner Light; Aragorn and Arwen, Wed; Due Diligence; Ordeal of Nylea; Crystalline Armor; Super Strength; Colossification; Thran Power Suit; Dawn of a New Age; Flowering of the White Tree; Concerted Effort; Sundering Growth; Karametra, God of Harvests |
| ◇ | Appeal // Authority; Conclave Guildmage; Dina, Flesh Sower; Garnet, Princess of Alexandria; Katilda, Dawnhart Prime; Oath of Ajani; Emmara, Voice of the Conclave; Effie, Fast Learner; Serah Farron // Crystallized Serah; Torens, Fist of the Angels; Aerith, Last Ancient; Frondland Felidar; Lathiel, the Bounteous Dawn; Sigardian Paladin; Yasharn, Implacable Earth; Arming Gala; Kwia Vigorbloom; Light of Promise; Creeping Crystal Coating; Old-Growth Troll; Land Tax; Airbender Ascension; Blind Obedience; Griffin Aerie; Radiant Destiny |
| △ | Loxodon Smiter; Aang, A Lot to Learn; Pariah |
| ✗ | Quantum Entanglement |
