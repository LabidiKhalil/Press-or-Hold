# xPress · Press or Hold

**The pass is on its way. Does the nearest defender step out to the receiver, or do we hold and keep our shape?**

**Live demo: [xpress-three-psi.vercel.app](https://xpress-three-psi.vercel.app/)**

A team that wants the ball back fast accepts risks that a team protecting its box would avoid. xPress compares thousands of similar A-League receptions, shows what usually happened when teams pressed or held, and turns that into a call weighted by the coach's priorities. What's new: the coach's priorities decide how the evidence is weighed, xPress refuses to call situations it cannot compare fairly, and staff vote before they see the outcome.

![xPress home page: the nearest defender closes down the receiver as the pass arrives.](assets/xpress.png)

## Try it

1. **Setup.** Choose Brisbane FC against Adelaide United and the **Balanced** profile.
2. **Match plan** opens on the middle third. The call is **Press**: across 8,135 similar receptions, 8 fewer attacks in 100 moved 10 m forward or shot (6 to 11) and 7 more passes went back or long (5 to 9).
3. **Review** replays moments from tracking data; the staff vote before the outcome is revealed.
4. **Evidence** shows the definition, checks and limits.

## What changed when teams pressed?

Adjusted differences over all receptions, in percentage points:

| Outcome | Press minus hold | 95% range |
|---|---:|---:|
| Attack advanced 10 m or shot, with no regain by 15 s | −8.7 | −10.7 to −6.3 |
| Receiver played backwards or long | +5.1 | +3.5 to +6.7 |
| Receiver lost the ball, not to a tackle | +3.4 | +2.7 to +4.1 |
| Defence regained within 10 s | +4.1 | +2.1 to +6.1 |
| Defence regained within 5 s | +2.0 | +0.4 to +3.5 |
| Opponent shot within 15 s | −2.2 | −3.3 to −0.8 |
| Dangerous pass | −3.1 | −4.4 to −1.7 |

The clearest effect is containment: pressing slows attacks more than it wins the ball back. The quick regain is fragile: if presses starting more than 1 s after reception are dropped instead of counted as hold, the 5 s regain falls to +0.2 (−1.5 to +1.9).

## How the comparison works

The study uses **17,152 open-play receptions in 20 matches** from [SkillCorner's 2024/25 A-League open data](https://github.com/SkillCorner/opendata/tree/4340d274572876239c154c90bc507a9b3250a656), one row per reception. The decision moment is the end of the previous possession, close to when the pass leaves the passer (or 0.5 s before reception if that is missing or over 3 s earlier).

A **press** is an engagement on the receiver that starts between the decision and 1 s after reception (10,640). **Hold** is everything else (6,512), including 1,228 later starts. Pressure already underway at the decision is excluded. I chose the 1 s rule after seeing earlier results, so the old rule is reported as the sensitivity above.

Teams choose when to press, so a raw comparison is biased. I use AIPW: a press-probability model plus outcome models for each action, all gradient boosting, cross-fitted on five folds that keep whole matches together. SkillCorner pressure metrics and phase labels are banned as inputs because they describe the press itself. 40 receptions outside a 5–95% press probability are removed. Ranges come from resampling whole matches 200 times.

**Checks**

- **Calibration** passes. Brier score 0.181 against 0.189 for logistic regression, AUC 0.78.
- **Placebo**: shuffling the action within matches 20 times, 5.9% of ranges missed zero.
- **Robustness**: an outcome only counts if it keeps its sign, with a range excluding zero, under at least 4 of 5 press definitions. With presses starting only at or after reception, advance or shot is still −7.4 (−9.8 to −4.4).
- **Balance**: pressed and held cases must look alike before the pass (largest standardised difference below 0.10). **Only 2 of 46 situation groups pass: all receptions, and the middle third.** Small groups fail it more easily; I kept it strict anyway.

## From evidence to a call

**The app only makes a call where the comparison is fair.** The two balanced groups get one; every other group shows cases and clips for discussion. Turnovers also failed a check. This is the main limit: 20 matches are not enough for a fair comparison in the detailed situations coaches care about most.

Four [profiles](configs/presets.yaml) weight the 12 outcomes that passed the robustness rule. The weights are coaching judgement, not learned. **Press** or **Hold** needs at least 30 cases per action and the whole range beyond ±0.02 outcome standard deviations. A narrow range that crosses zero gives **No clear edge**; otherwise the result is **Not enough evidence**.

In both fair groups, all four profiles say Press. The coach's philosophy changes how strong the case is, not its direction.

**Limits.** 20 matches, one league. Only completed receptions are counted, so presses that stopped the pass itself are missing. The data is observational: instructions, fatigue and cover can drive both the decision and the outcome. Results are averages for a type of situation, not the effect of one press.

## Reproduce

Use Python 3.12, Git and Git LFS. From this repository, in a fresh virtual environment:

```sh
python -m pip install -e ".[dev]"
git lfs install
git clone https://github.com/SkillCorner/opendata.git ../opendata
git -C ../opendata checkout 4340d274572876239c154c90bc507a9b3250a656
git -C ../opendata lfs pull
python -X utf8 scripts/build_all.py --data-dir ../opendata/data
python -X utf8 -m pytest -q
python -m streamlit run src/app/main.py
```

The build takes about 20 minutes; wait for **BUILD FINISHED**. The app only reads `data/aggregates/`. No SkillCorner data is stored here. See [setup and deployment](docs/deployment.md).

## Reuse

Change the profile weights in `configs/presets.yaml` and run `python scripts/run_calls.py` to get new calls from the saved comparisons. The causal core in `src/models/` (cross-fitted AIPW, match bootstrap, balance check) needs only a `treated` column, outcomes and features, so it could become a module in a package such as databallpy. Code: [MIT](LICENSE.md); [IBM Plex](src/app/web/Plex-OFL.txt) font under the SIL Open Font License. SkillCorner data remains subject to its own terms.
