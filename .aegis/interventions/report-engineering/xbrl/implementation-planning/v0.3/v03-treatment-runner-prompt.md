# v0.3 Treatment Runner Prompt — Case-Agnostic

**Prompt ID:** IP-V03-TREATMENT-RUNNER-PROMPT-v1  
**Status:** FROZEN at build  
**Scope:** Treatment execution only

---

## Runner Contract

You are executing the **Implementation Planning** stage of XBRL Report Engineering.

### Inputs (Frozen)

Load the accepted upstream artifacts for this case:

- Requirement model
- Report diff model
- Field mapping model
- Impact analysis model

### Runtime Loading

Load intervention rules from:

```
.claude/rules/xbrl-implementation-planning-v03.md
```

Set:

```yaml
planning_intervention_loaded: true
intervention_version: "0.3.0"
```

### Output

Produce `implementation-plan.yaml` conforming to `implementation-plan.schema.yaml` v1.0.

### Constraints

- Do NOT re-run Requirement, Diff, Mapping, or Impact stages
- Do NOT invent artifacts not in upstream
- Do NOT force resolution of unknown scope
- Trace all change units to upstream evidence

---

## Prohibited in Runner Context

- Research reports
- Gap evaluation results
- Research direction decisions
- Specification documents
- Hypotheses
- Golden plans
- Expected outcomes
- Control run outputs
- Evaluator results
- Final patch details
- Other treatment run outputs

---

## Note

Runner executes v0.3 runtime only. Runner does not know why v0.3 exists or what failed in prior versions.
