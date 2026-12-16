# Data schema

All tables are built from the [SkillCorner open data](https://github.com/SkillCorner/opendata)
(A-League 2024/25, 20 matches) and saved in `data/aggregates/` by the build scripts.

## `possessions.parquet`: the analysis table

**One row = one opponent open-play possession, at the moment the player receives the ball.**
Possessions that start from a set piece (throw-in, free kick, goal kick, corner) or with an unknown start are excluded.
Built by `scripts/build_table.py`. Current size: 16,929 rows (12,006 pressed, 4,923 held). Three possessions without a location are dropped.

"Attacking team" = the team with the ball. "Defending team" = the team deciding whether to press.

### Identifiers

| Column | Meaning |
|---|---|
| `match_id` | SkillCorner match id |
| `event_id` | SkillCorner id of the possession event (unique within a match) |
| `period` | 1 or 2 |
| `frame_start`, `frame_end` | Video frames (10 per second) when the possession starts and ends |
| `attacking_team_id`, `defending_team_id` | Team with the ball / team deciding whether to press |
| `player_id`, `player_name` | The ball carrier |

### Features (known at reception: the moment of the decision)

| Column | Meaning |
|---|---|
| `x`, `y` | Where he receives, in metres on a 105 × 68 pitch. x > 0 = towards the goal he attacks; y = left (+) / right (−) |
| `pass_distance_received` | Length of the pass he received (empty if he did not receive a pass, e.g. an interception) |
| `n_defenders_goal_side` | **Rest defence:** number of defenders between him and the goal he attacks |
| `last_line_height` | **Rest defence:** height of the defending team's last line, in metres from its own goal |
| `minute` | Match minute |
| `third` | Defensive / middle / attacking third (from the attacker's view) |
| `channel` | Wide left, half-space left, centre, half-space right, wide right |
| `start_type` | How he got the ball: pass reception, interception, recovery, keep possession |
| `received_from` | **Trigger:** direction of the pass he received (backward = back pass); `not_a_pass` otherwise |
| `high_pass` | Whether the pass he received was in the air (`yes` / `no` / `not_a_pass`) |
| `role` | **Trigger:** carrier's role group (GK, CB, FB, DM, MF, W, FW) |
| `defending_phase` | The defending team's phase: high / medium / low block, transition, chaotic… |
| `organised_defense` | Whether the defending team was organised (`yes` / `no` / `unknown`) |
| `game_state` | Score state for the attacking team: winning / drawing / losing |

**Never used as features:** SkillCorner's pressure measures (overall pressure, time to impact,
space constraint, reception difficulty, passing-option ease). They describe the press itself,
so a model would "learn" the treatment from them. A test enforces this.

### Treatment (pressed or held)

| Column | Meaning |
|---|---|
| `pressed` | **Main treatment.** True if at least one defender engaged the ball carrier during this possession (SkillCorner on-ball engagement) |
| `pressed_within_2s` | Robustness version: the first engagement starts within 2 s of the reception |
| `pressed_excl_other` | Robustness version: ignores engagements of subtype "other" |
| `n_engagements` | Number of engagements on this possession |
| `first_engagement_subtype` | pressure, pressing, recovery_press, counter_press, other (empty if held) |
| `first_presser_id` | Player id of the first defender who engaged (empty if held) |

### Outcomes (what happened next; measured the same way for pressed and held)

| Column | Meaning |
|---|---|
| `regain_5s` | **Primary.** The defending team starts a possession within 5 s of the reception |
| `epv_delta` | **Primary.** Change in the attacking team's expected possession value over this possession (SkillCorner EPV). Lower = better for the defence |
| `forced_backward` | **Secondary.** The carrier passed backward, lost the ball or cleared it |
| `shot_15s` | **Secondary.** The attacking team shot within 15 s, before the defending team won the ball |

All windows and lists can be changed in `configs/settings.yaml`.
