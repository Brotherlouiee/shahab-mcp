# Semantic relation schema

Native Graphify relations stay within the installed extraction schema. `SEMANTIC_RELATION_MAP.json` supplies typed semantics; it is not a replacement Graphify graph. All directed relations mean source→target. Reverse traversal is only a search operation, not a claim that the relation reverses. `related_to` is the sole symmetric type. `EXTRACTED` means the source directly supports the relationship; `INFERRED` means a cross-document mapping is reasoned from cited source statements and is never labeled extracted.

| Type | Direction | Domain → range |
|---|---|---|
| `precedes` | source precedes target | workflow step -> next workflow step |
| `lists_contract_for` | source -> target | tool contract table -> listed tool/contract |
| `applies_control_to` | source -> target | tool/capability -> applicable engineering control |
| `requires` | source -> target | capability/process -> prerequisite/control |
| `decomposes_into` | source -> target | architecture -> responsibility layer |
| `defines` | source -> target | acceptance/contract rule -> status, contract, or behavior |
| `includes` | source -> target | report/transfer package -> required manifest or item |
| `classifies` | source -> target | classification rule -> outcome classes |
| `prohibits` | rule -> prohibited action | active scope/rule -> forbidden behavior |
| `constrains` | source -> target | scope/control -> constrained process or allowed mechanism |
| `supersedes` | current rule -> historical rule/guidance | current rule -> historical rule |
| `distinguishes` | source -> target; not a causal inverse | concept -> contrasted concept |
| `refines` | general principle -> specific control | general rule -> specific implementation/control |
| `supports` | source -> target | evidence/control -> validation or acceptance |
| `validated_by` | source -> target | acceptance/security gate -> validating user journey or test |
| `preserves` | process -> property/data | extraction process -> retained content/structure |
| `reinforces` | source -> target | rule -> consistent rule |
| `qualifies` | source -> target | evidence qualification -> historical/current claim boundary |
| `alternative_to_prohibited_action` | permitted method -> prohibited method | targeted discovery -> crawler prohibition |
| `related_to` | symmetric conceptual association; traversal in reverse is not a directed claim | engineering concept -> engineering concept |
