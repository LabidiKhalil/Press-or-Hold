# xPress · Press or Hold

**The pass is on its way. Do we step out to the receiver or keep our shape?**

A coaching staff can watch a press fail and still disagree about the decision. A team looking for a quick regain might accept a risk that a team protecting its box would avoid. xPress lets the room vote first, watch what happened, then compare how similar situations went under each set of priorities.

## Try one decision

In **Find**, select Brisbane FC defending against Adelaide United on 23 November 2024. Click the **Goal kick** row name to compare all thirds. Choose **Gegenpress**, then open **Team meeting**. Pause at the first example, in the 11th minute. Who covers the inside pass if the nearest defender steps out?

Brisbane pressed. They didn’t regain possession within five seconds. Across the study, **Hold** clears the threshold for Gegenpress in this group (59 pressed, 94 held). Switch to **Balanced** and the call becomes **No clear edge**. The weight on a quick regain changes. The football stays the same.

![Goal kicks under Gegenpress. The comparison covers 153 cases across matches. Five moments from this fixture appear on the pitch.](assets/xpress.png)

The pitch and list follow the match filters. The call always compares both actions across matches for the group named above it. Trigger tags can overlap. **Player review** follows the nearest defender at decision time, who may be covering a teammate. It gives the staff clips to discuss without grading the player.

**How much does philosophy change?** Excluding the overall row and groups defined by turnovers, 12 of 38 situation groups change label across the four profiles. None flips directly between Press and Hold. The practical difference is often whether the evidence is clear enough to make a call at all.

## What changed when teams pressed?

The clearest difference was how often the opposition got through. The quick regain was more sensitive to how a press was defined.

| Outcome | Press minus hold, percentage points | 95% range |
|---|---:|---:|
| Attack advanced at least 10 m or shot, with no defensive regain by 15 s | −8.7 | −10.7 to −6.3 |
| Receiver played backwards or long | +5.1 | +3.5 to +6.7 |
| Defence regained within 10 s | +4.1 | +2.1 to +6.1 |
| Defence regained within 5 s | +2.0 | +0.4 to +3.5 |
| Opponent shot within 15 s | −2.2 | −3.3 to −0.8 |

A backward pass may have been planned. These are adjusted differences in an observational study. Cover, instructions and intent can still influence both the decision and the outcome.

## How the comparison works

The study uses **17,152 receptions in 20 matches** from [SkillCorner’s 2024/25 A-League open data](https://github.com/SkillCorner/opendata/tree/4340d274572876239c154c90bc507a9b3250a656). The previous possession’s end approximates pass release. If missing or over three seconds earlier, the snapshot is half a second before reception. Restarts and recoveries can lack a preceding pass.

Pressure already underway before the decision is excluded. A linked engagement starting from the decision through one second after reception counts as **press** (10,640). **Hold** (6,512) includes 1,228 later starts. Dropping those later starts reduces the five-second regain estimate to **+0.2 points** (−1.5 to +1.9). Excluding presses that began before reception still gives −7.4 points for advances or shots without a regain (−9.8 to −4.4).

Teams choose when to press. To adjust for observed differences, the analysis combines estimated press probabilities with separate outcome predictions for each action (AIPW). Gradient boosting models predict on held-out matches in five folds. Pressure metrics and phase labels stay out of the inputs. Removing 40 cases outside the 5–95% probability window leaves 17,112. Ranges resample whole matches 200 times with predictions fixed.

The press model passed the calibration check. Its Brier score was 0.181 against 0.189 for logistic regression (lower means smaller probability errors). Across 20 within-match shuffles, 5.9% of placebo ranges missed zero. The late-start rule and placebo criterion changed after earlier results. **Turnovers failed the balance check** and are for discussion only. With just 20 matches and many overlapping comparisons, treat these findings as provisional.

## From evidence to a call

[Four profiles](configs/presets.yaml) express coaching judgements. Eligible outcomes must show consistent evidence under at least four of five definitions. Each outcome is scaled by its variability, oriented in favour of the defence and weighted within each resample. Counts use the smallest available sample per action among contributing outcomes.

**Press** or **Hold** requires at least 30 cases per action and the whole range beyond +0.02 or −0.02 respectively. Otherwise a narrow range gives **No clear edge**. Missing, sparse or unresolved wide comparisons give **Not enough evidence**. Open **How sure?** for the numbers.

## Reproduce

Use Python 3.12, Git and Git LFS. From this repository in a fresh virtual environment, run

```sh
python -m pip install -e ".[dev]"
python -X utf8 -m pytest -q
git lfs install
git clone https://github.com/SkillCorner/opendata.git ../opendata
git -C ../opendata checkout 4340d274572876239c154c90bc507a9b3250a656
git -C ../opendata lfs pull
python scripts/build_all.py --data-dir ../opendata/data
python -X utf8 -m pytest -q
python -X utf8 scripts/run_reception_sensitivity.py
python -m streamlit run src/app/main.py
```

The build saves tables and tracking replays under `data/aggregates/`. Streamlit reads them without fitting models. Before a build it opens with labelled sample data. See [setup and private deployment](docs/deployment.md).

## Reuse

Change the profile weights and run `python scripts/run_calls.py` to reuse the saved comparisons. The [MIT-licensed code](LICENSE.md) uses pandas, NumPy, PyArrow, PyYAML, scikit-learn, joblib, Matplotlib, Streamlit and browser SVG. [Manrope is bundled under the SIL Open Font License](src/app/web/Manrope-OFL.txt). SkillCorner data remains subject to its own terms.
