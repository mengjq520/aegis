# SVN Query

Use the SVN working copy as a source of business and design knowledge. The index at `svn-index.md` is a navigation aid; the authoritative knowledge remains in the original SVN documents.

When SVN knowledge is relevant, consult the index to identify the likely domain and repository-relative path. Search only the relevant area, then read the source material needed to answer the current question. Do not read whole directories by default. If the index has no matching domain, say so and do not guess a path.

If the working copy is available, use `SVN_DOCS_ROOT` as its root. Check the relevant path with `svn info`; use `svn cat -r <revision>` or other read-only repository queries when freshness matters; `svn update` requires explicit authorization to change the working copy. If update fails, a local copy may still be used, but state its revision and freshness limitation. Use targeted search and bounded reads for large documents.

For documents you rely on, preserve the repository-relative path and revision (for example, `path/to/design.md@r1234`). Distinguish:
- **Documented**: supported by the SVN source; cite path and revision.
- **Inferred**: inferred from code or other evidence, not stated in the document.
- **Unknown**: not established by the available sources.

When documents conflict with each other or with current code, surface the sources and revisions, assess their authority and freshness, and verify against authoritative task requirements where applicable. Do not silently turn an inference into a business rule.

SVN access is read-only. You may use `svn info`, `svn log`, `svn list`, `svn cat`, `svn status`, and, only with explicit authorization, `svn update`. Do not commit, add, delete, revert, move, or directly edit the SVN working copy. If documentation should change, provide a proposed change separately.
