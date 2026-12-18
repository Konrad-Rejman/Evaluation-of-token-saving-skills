## Statistical Evaluation of Sonnet and Cross-Model Performance

### Statistical Methodology

To maintain methodological consistency with the Opus evaluation, the Sonnet analysis employed paired statistical comparisons across 45 coding tasks under four experimental conditions: Baseline, Concise, Caveman and Ponytail. The combined cross-model dataset comprised 360 experimental observations, with 180 observations per model.

The Wilcoxon signed-rank test was used to evaluate paired task-level cost differences, whilst McNemar's exact test assessed differences in binary task correctness. Holm correction was applied separately to the five pairwise comparisons for each outcome and model, using a significance threshold of 0.05.

Uncertainty was quantified using paired percentile bootstrap confidence intervals with 10,000 resamples and a fixed random seed of 2026. For direct cross-model comparisons, identical task indices were resampled across both models, preserving the matched experimental design. Cross-model comparisons and sensitivity analyses were treated as exploratory.

### Sonnet Results

Table 1 summarises the performance and expenditure associated with each experimental condition on Sonnet.

**Table 1. Sonnet performance across 45 coding tasks per condition.**

| Condition | Tasks solved | Pass rate (%) | Total cost ($) | Cost per solved task ($) | Cost saving (%) |
|---|---:|---:|---:|---:|---:|
| Baseline | 18/45 | 40.00 | 13.461 | 0.748 | — |
| Concise | 20/45 | 44.44 | 11.937 | 0.597 | 11.32 |
| Caveman | 20/45 | 44.44 | 14.204 | 0.710 | −5.52 |
| Ponytail | 22/45 | 48.89 | 10.234 | 0.465 | 23.98 |

Ponytail achieved the largest observed reduction in aggregate expenditure, decreasing total cost by 23.98% relative to baseline (95% bootstrap CI: 14.15–34.48%). The paired cost difference remained statistically significant following Holm correction (adjusted p ≈ 0.0001).

Concise also demonstrated a statistically significant reduction in task-level costs relative to baseline (adjusted p = 0.0076), with an observed aggregate saving of 11.32%. However, its aggregate cost-saving confidence interval included zero (95% CI: −0.13–23.42%). This distinction reflects the different quantities evaluated by the rank-based Wilcoxon test and the bootstrap estimate of aggregate expenditure.

Conversely, Caveman increased aggregate expenditure by 5.52% relative to baseline and was 18.99% more expensive than Concise. The latter comparison remained statistically significant following Holm correction (adjusted p = 0.0213).

Ponytail achieved the highest observed pass rate of 48.89%, representing an improvement of 8.89 percentage points over baseline. Nevertheless, McNemar's exact tests identified no statistically significant correctness differences following Holm correction.

Ponytail also achieved the lowest observed cost per successfully solved task ($0.465; 95% CI: $0.318–$0.717), representing an approximately 37.8% improvement in cost efficiency relative to baseline.

### Cross-Model Comparison

To investigate whether skill effectiveness depended on the underlying model, direct cross-model comparisons were conducted using matched bootstrap resampling. Relative cost savings were compared rather than absolute expenditure to account for differences in model pricing and baseline expenditure.

**Table 2. Cross-model differences in cost-saving effectiveness.**

| Comparison | Opus saving (%) | Sonnet saving (%) | Difference (pp) | 95% CI (pp) |
|---|---:|---:|---:|---:|
| Concise vs Baseline | 9.79 | 11.32 | +1.53 | −13.33 to 18.15 |
| Caveman vs Baseline | 2.46 | −5.52 | −7.98 | −26.12 to 12.29 |
| Ponytail vs Baseline | 24.44 | 23.98 | −0.46 | −14.11 to 14.08 |
| Caveman vs Concise | −8.12 | −18.99 | −10.87 | −26.24 to 4.40 |
| Ponytail vs Concise | 16.24 | 14.27 | −1.97 | −12.23 to 7.08 |

*Note: Differences are calculated as Sonnet minus Opus. Positive values indicate greater relative savings on Sonnet.*

Ponytail produced similar observed aggregate cost reductions on Opus (24.44%) and Sonnet (23.98%). The estimated cross-model difference was −0.46 percentage points, with a 95% confidence interval ranging from −14.11 to 14.08 percentage points.

All five cross-model cost-saving confidence intervals included zero, providing insufficient evidence to establish model-dependent differences in cost-saving effectiveness.

Regarding correctness, Ponytail produced an observed improvement of 8.89 percentage points on Sonnet, compared with a reduction of 2.22 percentage points on Opus. The resulting cross-model difference was 11.11 percentage points (95% CI: −2.22 to 24.44).

All cross-model correctness confidence intervals included zero. Consequently, whilst the observed results suggest potentially different responses to the skills, the available evidence does not establish clear cross-model differences. Furthermore, the absence of statistically established differences should not be interpreted as evidence of equivalence.

### Robustness and Sensitivity Analysis

Sensitivity analysis investigated whether Ponytail's cost-saving effectiveness depended on benchmark composition. Three task subsets were evaluated: the complete dataset (45 tasks), a subset excluding tasks associated with flaky tests (28 tasks), and a subset excluding the httrack repository (21 tasks).

**Table 3. Sensitivity of Ponytail cost savings relative to baseline.**

| Model | All tasks (%) | Without flaky-fixed (%) | Without httrack (%) |
|---|---:|---:|---:|
| Opus | 24.44 | 20.13 | 12.48 |
| Sonnet | 23.98 | 16.87 | 6.25 |

Positive observed cost savings persisted across all evaluated subsets. However, excluding httrack substantially reduced the magnitude of savings for both models.

For Sonnet, the estimated saving decreased to 6.25% after excluding httrack, with a confidence interval spanning zero (95% CI: −2.96–14.42%). The corresponding Wilcoxon comparison was not statistically significant at the unadjusted 0.05 threshold.

Despite this reduction, Ponytail retained the lowest observed cost per solved task on Sonnet across all three subsets. In contrast, its cost per solved task on Opus increased relative to baseline after excluding httrack.

These findings suggest that Ponytail's cost-saving magnitude is sensitive to benchmark composition, whilst its observed cost efficiency on Sonnet remains comparatively consistent across the evaluated subsets.

### Discussion

The findings identify Ponytail as the most promising evaluated skill in terms of aggregate expenditure and observed cost efficiency. Its cost-saving benefits were supported by paired statistical testing on both models, suggesting potential applicability across different Claude model configurations.

However, the results also demonstrate that token-saving interventions do not necessarily translate into lower overall expenditure. Caveman's increased cost relative to Concise on Sonnet illustrates the importance of evaluating actual financial expenditure rather than assuming that more restrictive instructions inherently improve efficiency.

The direct cross-model analysis did not establish clear differences in skill effectiveness. Nevertheless, the sensitivity analysis highlights the importance of task selection when evaluating cost-saving interventions. Consequently, claims regarding broader effectiveness should remain conditional on the characteristics of the evaluated benchmark.

### Limitations

Several limitations should be considered. First, the evaluation comprised only 45 matched coding tasks, restricting statistical power and generalisability. Second, each model-condition-task combination contained a single experimental observation, preventing independent estimation of repeated-run variability.

Third, httrack accounted for 24 of the 45 tasks (53.33%), creating a substantial concentration within one software repository. The sensitivity analysis demonstrated that this benchmark composition influenced the magnitude of observed cost savings.

Finally, non-significant correctness comparisons do not establish equivalence or non-inferiority. The bootstrap confidence intervals were not adjusted for multiple comparisons, and the direct cross-model and sensitivity analyses were exploratory.

Future evaluations should incorporate more diverse repositories, repeated experimental runs and predefined correctness non-inferiority margins to establish whether cost reductions can be achieved without practically meaningful degradation in task performance.

### Conclusion

Ponytail demonstrated statistically supported cost reductions on both Opus and Sonnet, achieving approximately 24% aggregate savings relative to baseline. Although no statistically significant correctness differences were detected, preservation of correctness cannot be conclusively established. The findings support further investigation of Ponytail as a cost-saving intervention, whilst highlighting the importance of benchmark diversity, statistical uncertainty and model-specific evaluation.