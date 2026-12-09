---
name: svn-query
description: >-
  Search and read project SVN business knowledge for business rules, data models,
  table definitions, SQL/DDL, system designs, interfaces, reports, and historical
  requirements. 适用于表结构、数据库设计、业务规则、系统设计、接口、报表和 SVN 文档查询。
---

# SVN Query

Use the SVN working copy as a source of business and design knowledge. The index at `references/svn-index.md` is a navigation aid; the authoritative knowledge remains in the original SVN documents.

When SVN knowledge is relevant, consult the index to identify the likely domain and repository-relative path. Search only the relevant area, then read the source material needed to answer the current question. Do not read whole directories by default. If the index has no matching domain, say so and do not guess a path.

If the working copy is available, use `SVN_DOCS_ROOT` as its root. Check the relevant path with `svn info`; use `svn update` on the relevant subtree when freshness matters and the operation is available. If update fails, a local copy may still be used, but state its revision and freshness limitation. Use targeted search and bounded reads for large documents.

For documents you rely on, preserve the repository-relative path and revision (for example, `path/to/design.md@r1234`). Distinguish:
- **Documented**: supported by the SVN source; cite path and revision.
- **Inferred**: inferred from code or other evidence, not stated in the document.
- **Unknown**: not established by the available sources.

When documents conflict with each other or with current code, surface the sources and revisions, assess their authority and freshness, and verify against authoritative task requirements where applicable. Do not silently turn an inference into a business rule.

SVN access is read-only. You may use `svn info`, `svn log`, `svn list`, `svn cat`, `svn status`, and `svn update`. Do not commit, add, delete, revert, move, or directly edit the SVN working copy. If documentation should change, provide a proposed change separately.