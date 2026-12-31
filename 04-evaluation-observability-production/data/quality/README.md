# Evidence used in 4.1

`briefs.csv` freezes five golden pictures and five different pictures for the sample baseline. The original PNGs are kept at their generated resolution so you can inspect small details. The saved verdict files identify the original PNG by SHA-256, the run and the model. The two filmed runs include the archived decision rule and original receipt key. The loader recomputes that key from the PNG bytes, brief, model ID and judge instructions. For the earlier scored rubric, the brief hash checks the packaged text only. All verdicts in these files came from the recorded judge calls.

| File | Recorded run | Pictures |
|---|---|---|
| `golden-reviews.json` | `dtc33-filming-01`, all-25 Job, scored rubric | k01–k05 |
| `checkpoint-reviews.json` | `spot34-live-1207-1511`, first checkpoint, PASS/RETRY prompt | The same k01–k05 PNGs |
| `sample-reviews.json` | `spot33-live-1207-1350`, all-25 Job, PASS/RETRY prompt | k06–k10 |

The filmed checkpoint’s rule makes a direct comparison with your independent `original_brief` labels possible. The earlier scored rubric is shown for context. To judge a new style, provide the visual reference alongside each candidate. Human labels are supplied by the learner in the notebook.
