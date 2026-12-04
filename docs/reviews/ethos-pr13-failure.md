# PR13 concentrated-impact regression

Inspected existing isolated review at c6ac851ba74dc225e5d92589817cc48caeeced22 and its saved failing test log. No live data or policy thresholds changed.

`test_severe_concentrated_harm_is_not_averaged_away` supplies20 weight units for low impact and1 for maximal impact. Current `derive` blends the weighted mean with the maximum at35%, then rounds seven times that value upward. Exact reproduction:

```json
{
  "small_cost": 0.0018526785714285715,
  "mean_cost": 0.04938350340136054,
  "concentrated_cost": 1,
  "concentration_share": 0.35,
  "eth_value": 0.3820992772108843,
  "grade": 3
}
```

The maximum impact is retained in a field but still diluted in the grade. As unaffected weight grows, the grade approaches ceil(7*0.35)=3, so the current blend cannot guarantee the documented redesign condition above grade4. The test requires grade>4; weakening that assertion would conceal the conflict.

A specification-consistent fix must decide whether worst-case impact sets a grade floor or changes the ETH aggregation itself. These choices also change excellence and application heat differently. Preserve the existing threshold and reconcile the intended formula before implementation; do not insert an unexplained numeric floor just to pass one case. Follow-up tests should vary unaffected population weights, tail share, severity boundaries and nonfinite numerical inputs.

Source reconciliation: research/ethos_symprev/ETHOS_SYMPREV_PACKET.md explicitly specifies the same0.65/0.35 formula and calls both blend and grade4 boundary design hypotheses (lines50–69). This is a specification/test conflict, not merely an accidental code divergence. A user clarification is pending: highest-individual-impact grade floor versus retained blended grade with a separate severe-impact warning. No behavior changed while awaiting that decision.
