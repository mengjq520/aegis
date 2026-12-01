# Development task handoff

Use this handoff after a finalized Dev Hub requirement analysis (104), overview design (102), detailed design (103), or architecture design (106). Requirement analysis must have a finalized, checked `requirements.md`; design tasks must have `design-plan-writeback` result `READY`. This step creates or starts the next work item only. It does not authorize coding or code tests in the source task.

## Resolve the task

1. Read the source task with `get_task_info`. Confirm its task number, type, requirement number, product identifiers, status, and available assignment, priority, project, and version values. Accept only types 104, 102, 103, and 106.
2. Read the authoritative requirement with `get_story_info`. Use the source task's `tproduct_id` to query `get_task_list` for that requirement, without a task-type filter. Read every page, deduplicate by task number, and inspect candidate task details.
3. Reuse a development task only when its type is 2 and its `pre_task_number` equals the current source task number. If exactly one match exists, use it. If multiple matches exist or the predecessor relationship cannot be confirmed, stop and report ambiguity; do not create another task.
4. If there is no match, check that no other handoff writer is concurrently creating a task for this source. Dev Hub provides no atomic deduplication key, so the handoff has one writer. Create one task with `create_task`, using type 2, `task_source="需求"`, the authoritative `product_no`, `story_num`, and `pre_task_number` for the current source task. Derive its name and scope from the finalized requirement/design; do not invent implementation details.

## Field values and state

- Required `assignee_id`: use the current source task's confirmed handler account; if absent, use the authoritative requirement handler account. Do not substitute a different owner field unless the platform identifies it as the handler. If neither is available, stop.
- Required `priority_name`: inherit the source task's confirmed priority; otherwise use the requirement's confirmed priority. Map confirmed dictionary codes to the `create_task` labels (`1` 紧急, `2` 高, `3` 中, `4` 低). If unavailable or unmappable, stop.
- Use confirmed project and version values when available. Omit optional estimates, dates, modules, review settings, and test settings when not confirmed.
- After creation, read the task list if needed to resolve the returned task number, then call `get_task_info`. Confirm type 2, requirement, predecessor, product, assignee, priority, and task identity before starting it.
- If the create result is unknown, query the requirement's full task list and inspect details for the matching predecessor before any retry. Never blindly repeat `create_task`.
- If the development task is pending (status 0), call `start_task`, then read back its status. If already active (status 1 or 4), do not start again. Completed, canceled, or otherwise non-startable tasks block the handoff.
- Report `READY` only after the task is verified and active. Keep the source task open if creation, identity verification, or start confirmation fails; preserve any confirmed task number and evidence.

## Result

Return the source task number and type, whether the development task was reused or created, its number and verified links, its final status, and any blocking evidence. The caller may continue only on `READY`.
