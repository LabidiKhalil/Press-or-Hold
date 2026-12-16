# Data schema

All tables are built from the [SkillCorner open data](https://github.com/SkillCorner/opendata)
(A-League 2024/25, 20 matches) and saved in `data/aggregates/` by the build scripts.

## `possessions.parquet`: the analysis table

**One row = one opponent open-play possession, at the moment the player receives the ball.**
Possessions that start from a free kick or corner, or with an unknown start, are excluded. Throw-ins and goal kicks are kept (they are pressing triggers).
Built by `scripts/build_table.py`. Current size: 17,977 rows (12,641 pressed, 5,336 held). A few possessions without a location are dropped.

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
| `pass_range_received` | Length band of the pass he received: short / medium / long (`not_a_pass` if none). Replaces `high_pass`, which described the pass he played *after* the decision |
| `role` | **Trigger:** carrier's role group (GK, CB, FB, DM, MF, W, FW) |
| `defending_phase` (NOT a model input: set from what happens after) | The defending team's phase: high / medium / low block, transition, chaotic… |
| `organised_defense` (NOT a model input) | Whether the defending team was organised (`yes` / `no` / `unknown`) |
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
| `shot_15s` | **Secondary.** The attacking team took a shot (end of the shooting possession) within 15 s, before the defending team won the ball |
| `forced_backward` | **Secondary.** The carrier passed backward, lost the ball or cleared it |
| `loses_ball` | The possession ended in a loss of the ball |
| `forced_back_or_long` | The carrier's pass went backward or was long |
| `pushed_wide` | The possession ended in a wide channel |
| `options_tight_end` | 1 if passing options at the end were hard or very hard (empty if SkillCorner gives no value) |
| `dangerous_pass` | He played a pass to a target SkillCorner flags as dangerous |

Model sign convention (`goals` in the settings): +1 if more is good for the defence; `epv_delta`, `shot_15s`, `dangerous_pass` are -1.

### Tracking features (present only if `data/aggregates/tracking_features.csv` exists)

Measured when the ball left the previous player, before the reception (a press may already be under way).

| Column | Meaning |
|---|---|
| `trk_nearest_def_dist` | Metres from the receiver to the nearest defender |
| `trk_def_within_10m`, `trk_att_within_10m` | Defenders / team-mates within 10 m of the receiver |
| `trk_def_goal_side` | Outfield defenders between him and their goal |
| `trk_def_length`, `trk_def_width` | Size of the defending outfield block |
| `trk_nearest_def_id` | Id of the nearest defender (player view only, never a feature) |

All windows and lists can be changed in `configs/settings.yaml`.

## Model outputs (written by `scripts/run_models.py` and `run_calls.py`)

| File | One row = | Main columns |
|---|---|---|
| `scores.parquet` | one possession | `propensity`, `kept`, one AIPW pseudo-outcome `psi_<goal>` per goal |
| `effects.parquet` | cell x goal | `level`, `cell`, `goal`, `effect` (pressed minus held), `lo`, `hi`, `benefit` (signed, good for defence), `sd`, `n_pressed`, `n_held` |
| `effects_boot.parquet` | cell x bootstrap draw | `cell`, `b`, one effect column per goal |
| `decisions.parquet` | preset x cell | `score`, `lo`, `hi`, `n_pressed`, `n_held`, `label` |
