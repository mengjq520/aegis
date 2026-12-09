---
name: svn-query
description: >-
  Search and read the project's SVN business knowledge when business rules,
  data models, table definitions, system designs, interfaces, reports, or
  historical requirements can clarify a task.
---

# SVN Query

Use the SVN working copy as a source of business and design knowledge. The index at `references/svn-index.md` points to the relevant source documents; it is a navigation aid, not the knowledge itself.

Search for the material that helps answer the current question. Follow related documents when they add useful context, but do not read whole directories by default. Use targeted search and bounded reads for large documents. You may combine SVN findings with the code graph, source code, tests, and Git history as the task requires.

For documents you rely on, preserve the repository-relative path and revision (for example, `path/to/design.md@r1234`). Distinguish:
- **Documented**: supported by the SVN source; cite path and revision.
- **Inferred**: inferred from code or other evidence, not stated in the document.
- **Unknown**: not established by the available sources.

If the working copy is available, use `SVN_DOCS_ROOT` as its root. Check the relevant path with `svn info`; update the relevant subtree when freshness matters and the operation is available. If update fails, use the local copy only with its revision and freshness limitation stated. Do not guess paths when the index has no match.

When documents conflict with each other or with current code, surface the sources and revisions, assess their authority and freshness, and verify against the task's authoritative requirements where applicable. Do not silently turn an inference into a business rule.

SVN access is read-only. You may use `svn info`, `svn log`, `svn list`, `svn cat`, `svn status`, and `svn update`. Do not commit, add, delete, revert, move, or directly edit the SVN working copy. If documentation should change, provide a proposed change separately.
