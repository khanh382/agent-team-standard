# Decision Gates

The Leader must create a decision gate and pause dependent work when a task requires an unresolved protected decision.

A gate record contains: gate ID, blocking task IDs, decision question, bounded options, context/evidence, impact of each option, default safe behavior, decision owner, created time, resolution and approver.

Workers must not bypass a gate by choosing the fastest option. If the owner does not respond, leave the task blocked or continue only with independent tasks that do not depend on the decision.
