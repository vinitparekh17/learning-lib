# Concept index

~~~concept-json
[
  {
    "id": "c-000001",
    "title": "Expected loss",
    "slug": "expected-loss",
    "canonical": "SDE_F02.md#derive-a-decision-threshold-from-losses",
    "primary_domain": "Mathematics",
    "secondary_domains": ["Business and economics"],
    "archetype": "Mathematical Exploration Arc",
    "aliases": ["expected decision loss"],
    "objectives": ["Weight each possible loss by its probability and derive the probability at which the preferred action changes."],
    "maturity": "Reviewed",
    "evidence": "F02 §5 uses constructed costs of 100 and 20. Equating the two expected losses gives a threshold of 1/6. The result assumes comparable loss units and independent choices.",
    "relationships": []
  },
  {
    "id": "c-000002",
    "title": "Expected value of sample information",
    "slug": "expected-value-of-sample-information",
    "canonical": "SDE_X04.md#information-is-not-the-decision",
    "primary_domain": "Business and economics",
    "secondary_domains": ["Mathematics", "Artificial intelligence"],
    "archetype": "Decision Arc",
    "aliases": ["EVSI", "decision value of an experiment"],
    "objectives": ["Estimate how much an experiment can reduce decision loss before paying for the observation."],
    "maturity": "Reviewed",
    "evidence": "X04 compares three constructed experiments under equal losses for choosing the wrong repair. Its source ledger distinguishes the historical references from the invented incident probabilities.",
    "relationships": [
      {"type": "Application of", "target": "c-000001", "explanation": "Compare the lowest expected loss before measuring with the average of the lowest losses after each possible result. In X04, experiment C changes beliefs but leaves the same repair optimal after either result, so its gross decision value is zero."}
    ]
  }
]
~~~
